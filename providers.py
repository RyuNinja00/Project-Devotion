"""Server-only model clients. No automatic switch to another host or to text-only photos."""

import base64
import hmac
import json
import math
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import timezone
from email.utils import parsedate_to_datetime

from estate import ROOMS, enum, field, find, number, person, require

DEFAULTS = dict(
    text_url="",
    text_model="",
    text_key="",
    image_mode="Off",
    image_url="",
    image_key="",
    image_model="",
    encoder="qwen_3_8b_fp8mixed.safetensors",
    vae="flux2-vae.safetensors",
    steps=4,
    refs=3,
)
POSES = [
    "Portrait by the window",
    "Full length fashion photograph",
    "Reading an old letter",
    "Relaxed candid photograph",
    "Formal evening portrait",
    "Playing the piano",
    "Sitting down to tea",
    "Walking among roses",
    "Rehearsing a greeting",
]
COMFY_NEGATIVE = (
    "minors, extra people, double faces, malformed anatomy, warped hands, "
    "CGI, illustration, lettering"
)


def check_image_response(response, status=None):
    """Report a provider decision without copying its response or any credentials."""
    if not isinstance(response, dict) or not response.get("error"):
        return
    error = response["error"]
    if isinstance(error, dict):
        for key in ("type", "code"):
            if str(error.get(key, "")).casefold() in {
                "content_policy_violation",
                "content_filter",
                "moderation_blocked",
                "safety_violation",
            }:
                prefix = f"HTTP {status}. " if status else ""
                raise ValueError(
                    prefix
                    + "Your image provider declined this request under its content policy."
                ) from None
    if not status:
        raise ValueError(
            "Your image provider reported an error. Check its logs for details."
        )


class Reply(str):
    """Text with an optional provider truncation flag, never interpreted as code."""

    def __new__(cls, text, cut=False):
        obj = super().__new__(cls, text)
        obj.cut = cut
        return obj


def chat_error(response, status=None):
    """Interpret structured status only. Ordinary in-character speech is never classified."""
    err = response.get("error") if isinstance(response, dict) else None
    codes = (
        {str(err.get(k, "")).lower() for k in ("code", "type")}
        if isinstance(err, dict)
        else set()
    )
    prefix = f"Provider HTTP {status}. " if status else "Provider "
    if codes.intersection(
        {
            "moderation_blocked",
            "content_filter",
            "safety_violation",
            "content_policy_violation",
            "content_filtered",
        }
    ):
        raise ValueError(
            prefix + "declined this text request under its content policy."
        )
    if status in (401, 403):
        raise ValueError(prefix + "access denied. Check the key and model permissions.")
    if status == 429:
        raise ValueError(prefix + "rate limit or quota reached. No automatic retry.")
    if status == 402 or "insufficient_quota" in codes:
        raise ValueError(prefix + "quota or plan issue. Check the subscription.")
    if codes.intersection(
        {"context_length_exceeded", "context_window_exceeded", "prompt_too_long"}
    ):
        raise ValueError(
            prefix
            + "context limit exceeded. Use a smaller scene window or reply limit."
        )
    if err and not status:
        raise ValueError(
            "Provider reported a text generation error. Check the model and endpoint."
        )


def validate_url(url):
    u = urllib.parse.urlsplit(url)
    require(
        u.scheme in ("http", "https")
        and u.hostname
        and u.username is None
        and not u.query
        and not u.fragment,
        "Enter an HTTP(S) server address without credentials, query or fragment.",
    )
    if u.port is not None:
        require(u.port > 0, "Invalid port.")
    return url.rstrip("/")


def config(old, d):
    c = old.copy()
    for k in ("text_url", "image_url", "text_model", "image_model", "encoder", "vae"):
        if k in d:
            val = field(d[k], 500)
            c[k] = validate_url(val) if k.endswith("_url") and val else val
    for k in ("text", "image"):
        if old[k + "_url"] != c[k + "_url"] or d.get("clear_" + k):
            c[k + "_key"] = ""
        if d.get(k + "_key"):
            c[k + "_key"] = field(d[k + "_key"], 1000)
    c["image_mode"] = enum(
        d.get("image_mode", c["image_mode"]), ["Off", "ComfyUI", "OpenAI-compatible"]
    )
    c["steps"] = number(d.get("steps", c["steps"]), 1, 50)
    c["refs"] = number(d.get("refs", c["refs"]), 1, 4)
    return c


def retry_delay(value, now):
    """HTTP Retry-After supports delta-seconds or an HTTP date.

    Missing/malformed values get a conservative 30-second local cooldown.
    Very long valid delays are not shortened to an earlier retry.
    """
    value = str(value or "").strip()
    if re.fullmatch(r"[0-9]+", value):
        return float(value)
    try:
        date = parsedate_to_datetime(value)
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        return max(0, date.timestamp() - now)
    except (ValueError, TypeError, OverflowError, OSError):
        return 30


class Cooldowns:
    """Process-local request admission by configured origin and credential.

    No raw credentials, network calls, sleepers or automatic replays. Only
    new requests are held; a request already in flight cannot be recalled.
    """
    LIMIT = 256

    def __init__(self, clock=time.monotonic, wall=time.time):
        self.clock, self.wall = clock, wall
        self.lock = threading.Lock()
        self.salt = secrets.token_bytes(32)
        self.deadlines = {}
        self.overflow_until = 0

    def identity(self, base, key):
        u = urllib.parse.urlsplit(base)
        origin = (
            u.scheme, u.hostname, u.port or (443 if u.scheme == "https" else 80)
        )
        return hmac.digest(self.salt, json.dumps([origin, key]).encode(), "sha256")

    def prune(self, now):
        for scope, deadline in list(self.deadlines.items()):
            if deadline <= now:
                self.deadlines.pop(scope)
        if self.overflow_until <= now:
            self.overflow_until = 0

    def check(self, scope):
        with self.lock:
            now = self.clock()
            self.prune(now)
            remaining = self.deadlines.get(scope, self.overflow_until) - now
        if remaining > 0:
            if math.isfinite(remaining) and remaining <= 86400:
                seconds = math.ceil(remaining)
                detail = f"Try again in {seconds} second{'' if seconds == 1 else 's'}."
            else:
                detail = "The provider indicated an extended wait."
            raise ValueError(f"Provider cooldown active; no request sent. {detail}")

    def record(self, scope, retry_after):
        delay = retry_delay(retry_after, self.wall())
        with self.lock:
            now = self.clock()
            self.prune(now)
            if delay <= 0:
                return
            deadline = now + delay
            if scope in self.deadlines or len(self.deadlines) < self.LIMIT:
                self.deadlines[scope] = max(
                    deadline, self.deadlines.get(scope, 0), self.overflow_until
                )
            else:
                # Do not evict an active limit and admit an early request.
                # At capacity, conservatively defer untracked identities.
                self.overflow_until = max(self.overflow_until, deadline)


_cooldowns = Cooldowns()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kw):
        return None


def request(base, path, key="", data=None, binary=False, timeout=120):
    h = {"Accept": "*/*"}
    if key:
        h["Authorization"] = "Bearer " + key
    if isinstance(data, tuple):
        data, h["Content-Type"] = data
    elif data is not None:
        h["Content-Type"] = "application/json"
        data = json.dumps(data).encode()
    base = validate_url(base)
    scope = _cooldowns.identity(base, key)
    req = urllib.request.Request(base + path, data=data, headers=h)
    _cooldowns.check(scope)
    try:
        with urllib.request.build_opener(NoRedirect).open(req, timeout=timeout) as res:
            raw = res.read(28_000_001)
            require(len(raw) <= 28_000_000, "Response exceeds the 28 MB limit.")
            return raw if binary else json.loads(raw)
    except urllib.error.HTTPError as e:
        with e:
            if e.code == 429:
                # Observe at the shared boundary even if the caller chooses
                # to preserve a partial result and handles the exception.
                _cooldowns.record(
                    scope, e.headers.get("Retry-After") if e.headers else None
                )
            if path in (
                "/images/generations",
                "/images/edits",
                "/prompt",
                "/chat/completions",
            ):
                try:
                    response = json.loads(e.read(65536))
                except (ValueError, OSError):
                    response = None
                if path == "/chat/completions":
                    chat_error(response, e.code)
                else:
                    check_image_response(response, e.code)
        if e.code == 429:
            raise ValueError(
                "Provider HTTP 429. Rate limit or quota reached. No automatic retry."
            ) from None
        raise ValueError(
            f"Provider returned HTTP {e.code}. Check model, endpoint, credentials and request support."
        ) from None
    except (OSError, TimeoutError):
        raise ValueError(
            "Provider unavailable or timed out. Check the server address from this computer."
        ) from None
    except json.JSONDecodeError:
        raise ValueError("Expected JSON. Check your server base URL.") from None


def multipart(fields, files):
    bound = secrets.token_hex(16)
    parts = []
    for name, val in fields.items():
        parts.append(
            f'--{bound}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{val}\r\n'.encode()
        )
    for name, mime, data in files:
        ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}[mime]
        parts.extend(
            [
                f'--{bound}\r\nContent-Disposition: form-data; name="{name}"; filename="devotion-{secrets.token_hex(12)}.{ext}"\r\nContent-Type: {mime}\r\n\r\n'.encode(),
                data,
                b"\r\n",
            ]
        )
    parts.append(f"--{bound}--\r\n".encode())
    return b"".join(parts), "multipart/form-data; boundary=" + bound


def text(c, messages):
    out = request(
        c["text_url"],
        "/chat/completions",
        c["text_key"],
        dict(
            model=c["text_model"],
            messages=messages,
            max_tokens=c.get("reply_cap") or (1024 if c.get("lab_selected") else 420),
            temperature=0.83,
        ),
    )
    return read_reply(out)


def read_reply(out):
    chat_error(out)
    try:
        choice = out["choices"][0]
        reason = choice.get("finish_reason")
        if reason in ("content_filter", "safety", "blocked", "content_filtered"):
            raise ValueError("Provider filtered the reply. No text was saved.")
        message = choice.get("message") or {}
        if message.get("refusal"):
            raise ValueError(
                "Provider returned a structured refusal. No text was saved."
            )
        reply = message.get("content")
        if isinstance(reply, list):
            reply = "".join(
                x["text"]
                for x in reply
                if isinstance(x, dict)
                and x.get("type") in ("text", "output_text")
                and isinstance(x.get("text"), str)
            )
    except (KeyError, IndexError, TypeError, AttributeError):
        raise ValueError(
            "Provider response did not match the chat completions format."
        ) from None
    cut = reason in ("length", "max_tokens")
    if isinstance(reply, str):
        reply = re.sub(r"<think>.*?</think>", "", reply, flags=re.DOTALL | re.I).strip()
        if "<think>" in reply.lower():
            raise ValueError(
                "Provider returned incomplete reasoning. Check the output token limit."
            )
    if not isinstance(reply, str) or not reply:
        if cut:
            raise ValueError(
                "Provider exhausted the output token limit before returning text."
            )
        raise ValueError(
            "Provider returned no visible text. Check the model and reasoning settings."
        )
    return Reply(field(reply, 24000, True), cut)


def probe(c, kind):
    if kind == "text":
        require(
            c["text_url"] and c["text_model"],
            "Save a chat endpoint and model ID first.",
        )
        return (
            "Chat replied · "
            + text(c, [dict(role="user", content="Reply with OK.")])[:80]
        )
    if c["image_mode"] == "ComfyUI":
        info = request(c["image_url"], "/object_info", c["image_key"], timeout=30)
        missing = set(
            n["class_type"] for n in graph(c, "test", ["x.png"], 1).values()
        ) - set(info)
        require(not missing, "Missing ComfyUI nodes: " + ", ".join(sorted(missing)))
        for t, k, v in [
            ("UNETLoader", "unet_name", "image_model"),
            ("CLIPLoader", "clip_name", "encoder"),
            ("VAELoader", "vae_name", "vae"),
        ]:
            values = info[t]["input"]["required"][k][0]
            if isinstance(values, list):
                require(c[v] in values, "Model not installed: " + c[v])
        return "ComfyUI reports all workflow nodes and selected files."
    require(c["image_mode"] != "Off", "Choose an image engine first.")
    data = request(c["image_url"], "/models", c["image_key"], timeout=25)
    return (
        "Model listed. Edits require a real generation test."
        if c["image_model"] in [a["id"] for a in data["data"]]
        else "Connected. Model not listed. Confirm editing support."
    )


def mime(raw):
    require(24 < len(raw) <= 16_000_000, "Use a valid image up to 16 MB.")
    if (
        raw.startswith(b"\x89PNG\r\n\x1a\n")
        and raw[12:16] == b"IHDR"
        and b"IEND" in raw[-32:]
    ):
        return "image/png"
    if raw.startswith(b"\xff\xd8\xff") and raw.rstrip().endswith(b"\xff\xd9"):
        return "image/jpeg"
    if (
        raw[:4] == b"RIFF"
        and raw[8:12] == b"WEBP"
        and raw[12:16] in (b"VP8 ", b"VP8L", b"VP8X")
    ):
        return "image/webp"
    raise ValueError("Only PNG, JPEG and WebP images are accepted.")


def visual_text(txt, source="Visual description"):
    # A small edit is unrelated to age. Only exempt the exact editing phrase.
    checked = re.sub(r"\bminor (?=adjustments?\b)", "", txt, flags=re.I)
    require(
        not re.search(
            r"\b(child\w*|underage|minors?|teen\w*|schoolgirl|loli)\b",
            checked,
            re.IGNORECASE,
        ),
        source
        + " · Studio is for fictional adults aged 21 or older. Check the age-related wording.",
    )
    return " ".join(txt.splitlines())[:800]


def plan(s, c, d):
    require(
        c["image_mode"] != "Off" and c["image_model"] and c["image_url"],
        "Set up your image engine in Settings first.",
    )
    a = person(s, d.get("id"))
    b = person(s, d["partner"]) if d.get("partner") else None
    require(not b or b is not a, "Choose a different second resident.")
    room = enum(d.get("room", a["room"]), ROOMS)
    pose = enum(d.get("pose", POSES[0]), POSES)
    inline = d.get("fresh") is True
    wardrobe = d.get("wardrobe", True)
    require(type(wardrobe) is bool, "Choose whether to include the saved wardrobe.")
    refs = []
    phrases = []
    ids = []
    subjects = [a, b] if b else [a]
    if b:
        require(
            not inline and all(r["refs"] for r in subjects) and c["refs"] >= 2,
            "Pairs need a primary reference for each person and a two-image editor.",
        )
    for index, r in enumerate(subjects):
        age = number(r["age"], 21, 99)
        outfit = r["outfits"][r["wear"]] if wardrobe else None
        pos = ["Left", "Right"][index] if b else "Only subject"
        phrase = f"{pos}: fictional adult woman aged {age}. {visual_text(r['look'])}."
        if outfit:
            ids.append(outfit["id"])
            phrase += f" Wardrobe: {visual_text(outfit['text'], 'Outfit')}."
            if outfit["notes"]:
                phrase += " " + visual_text(outfit["notes"], "Wardrobe corrections")
        if not inline:
            for key in r["refs"][: 1 if b else c["refs"]]:
                photo = find(r["photos"], key)
                refs.append(photo["src"])
                phrase += (
                    f" Image {len(refs)} fixes her face, hair, build and proportions."
                )
            if (
                not b
                and outfit
                and outfit["ref"]
                and r["refs"]
                and len(refs) < c["refs"]
            ):
                src = find(r["photos"], outfit["ref"])["src"]
                if src not in refs:
                    refs.append(src)
                    phrase += f" Image {len(refs)} is clothing reference only."
            for x in [x for x in r["photos"] if x["feedback"] and x["rating"]][:3]:
                phrase += (
                    (" Preserve: " if x["rating"] > 0 else " Avoid: ")
                    + visual_text(x["feedback"], "Likeness feedback")
                    + "."
                )
        phrases.append(phrase)
    prompt = (
        "Photorealistic editorial photograph. "
        + ("Exactly two distinct women. " if b else "Exactly one woman. ")
        + pose
        + " in a country estate "
        + room.lower()
        + ". "
        + " ".join(phrases)
        + " Natural light and real skin texture. Preserve each identity. No text or watermarks."
    )
    return dict(
        prompt=prompt,
        negative=COMFY_NEGATIVE if c["image_mode"] == "ComfyUI" else "",
        refs=refs,
        ids=[x["id"] for x in subjects],
        outfits=ids,
        room=room,
        pose=pose,
        model=c["image_model"],
        engine=c["image_mode"],
        seed=secrets.randbelow(2**48),
    )


def graph(c, prompt, paths, seed, duo=False, negative=COMFY_NEGATIVE):
    g = {}

    def node(k, t, **args):
        g[str(k)] = {"class_type": t, "inputs": args}
        return [str(k), 0]

    model = node(1, "UNETLoader", unet_name=c["image_model"], weight_dtype="default")
    clip = node(2, "CLIPLoader", clip_name=c["encoder"], type="flux2", device="default")
    vae = node(3, "VAELoader", vae_name=c["vae"])
    pos = node(4, "CLIPTextEncode", clip=clip, text=prompt)
    neg = node(
        5,
        "CLIPTextEncode",
        clip=clip,
        text=negative,
    )
    for idx, path in enumerate(paths):
        n = 20 + idx * 5
        img = node(n, "LoadImage", image=path)
        pixels = node(
            n + 1,
            "ImageScaleToTotalPixels",
            image=img,
            upscale_method="lanczos",
            megapixels=1.0,
            resolution_steps=1,
        )
        ref = node(n + 2, "VAEEncode", pixels=pixels, vae=vae)
        pos = node(n + 3, "ReferenceLatent", conditioning=pos, latent=ref)
        neg = node(n + 4, "ReferenceLatent", conditioning=neg, latent=ref)
    dims = dict(width=1152 if duo else 896, height=896 if duo else 1152)
    latent = node(6, "EmptyFlux2LatentImage", **dims, batch_size=1)
    sigmas = node(7, "Flux2Scheduler", steps=c["steps"], **dims)
    sampler = node(8, "KSamplerSelect", sampler_name="euler")
    noise = node(9, "RandomNoise", noise_seed=seed)
    guide = node(10, "CFGGuider", model=model, positive=pos, negative=neg, cfg=2.0)
    out = node(
        11,
        "SamplerCustomAdvanced",
        noise=noise,
        guider=guide,
        sampler=sampler,
        sigmas=sigmas,
        latent_image=latent,
    )
    node(
        13,
        "SaveImage",
        images=node(12, "VAEDecode", samples=out, vae=vae),
        filename_prefix="devotion/portrait",
    )
    return g


class JobCancelled(RuntimeError):
    """Local worker was cancelled; no implication about remote acceptance."""


def render(c, p, files, active=lambda: True):
    url, key = c["image_url"], c["image_key"]

    def checkpoint():
        if not active():
            raise JobCancelled("Local request cancelled.")

    def call(*args, **kwargs):
        # Never send another request following local cancellation. An in-flight
        # blocking HTTP request may still finish remotely; do not interrupt a
        # shared remote queue or retry an ambiguous submission.
        checkpoint()
        result = request(*args, **kwargs)
        checkpoint()
        return result

    checkpoint()
    if c["image_mode"] == "OpenAI-compatible":
        args = dict(
            model=p["model"],
            prompt=p["prompt"],
            n=1,
            size="1536x1024" if len(p["ids"]) > 1 else "1024x1536",
        )
        if files:
            body = multipart(
                args,
                [
                    ("image[]" if len(files) > 1 else "image", mt, raw)
                    for mt, raw in files
                ],
            )
            resp = call(url, "/images/edits", key, body, timeout=360)
        else:
            resp = call(url, "/images/generations", key, args, timeout=360)
        check_image_response(resp)
        item = resp["data"][0]
        require(
            item.get("b64_json"),
            "Your editor must return base64 image data, not a URL.",
        )
        return base64.b64decode(item["b64_json"], validate=True)
    paths = []
    for mt, raw in files:
        row = call(
            url,
            "/upload/image",
            key,
            multipart({"subfolder": "devotion"}, [("image", mt, raw)]),
        )
        paths.append("/".join(filter(None, [row.get("subfolder"), row["name"]])))
    g = graph(
        c,
        p["prompt"],
        paths,
        p["seed"],
        len(p["ids"]) > 1,
        p.get("negative", COMFY_NEGATIVE),
    )
    resp = call(url, "/prompt", key, {"prompt": g})
    check_image_response(resp)
    pid = resp["prompt_id"]
    for _ in range(300):
        hist = call(
            url, "/history/" + urllib.parse.quote(pid, safe=""), key, timeout=30
        ).get(pid)
        if hist:
            require(
                hist.get("status", {}).get("status_str") != "error",
                "ComfyUI execution failed. Check its console for model or memory errors.",
            )
            outs = hist["outputs"].get("13", {}).get("images", [])
            require(outs, "No image from ComfyUI output 13.")
            return call(
                url,
                "/view?"
                + urllib.parse.urlencode(
                    {k: outs[0].get(k, "") for k in ("filename", "subfolder", "type")}
                ),
                key,
                binary=True,
            )
        time.sleep(2)
    raise ValueError("ComfyUI wait limit reached. Check its queue before retrying.")
