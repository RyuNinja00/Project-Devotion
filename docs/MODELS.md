# Connect your models

See [Model Lab and provider selection](PROTOTYPE.md) for the new RedPill, NanoGPT and local presets. The Settings test below always exercises the custom endpoint. Choose Settings as the conversation route in Model Lab to use it for estate replies.

See [Connect the first model](../INSTALL.md#connect-the-first-model) for the additional House life switch that enables AI decisions. A saved chat endpoint by itself leaves resident choices in Local mode.

## Scene direction

Open **Messages → Scene** for a private conversation or a shared room. The settings remain local to that thread. **Inspect prompt** shows the draft and context before generation. Direct uses frank vocabulary where appropriate. Extended allows longer replies. These preferences never override boundaries. The default output limit is 420 tokens on the Settings route and 1,024 through Model Lab. You may select another limit for that conversation. The eight core Lab tasks and four D/s tasks have independent fixed comparison settings.

## Dialogue

1. Start your preferred OpenAI-compatible local server with a chat model loaded. Glimmer can be used through a compatible host.
2. Open **Settings → Model connections**. Supply the chat base URL ending in /v1, the exact loaded model ID and a key if the server requires one. Use the address shown by your model host. An example for a local process is http://127.0.0.1:1234/v1.
3. Save connections. Press **Test chat**. Check Generation queue for a short reply. A test sends a small request to the selected provider.
4. Use **Messages** to try private and shared-room conversations. If no URL or model is configured, the app uses scripted replies. A configured provider failure produces a failed job with an explicit retry option.

The server posts to /chat/completions. The app sends a character record plus a limited window of messages. It ranks older pinned notes and approved lessons by overlap with the current question. Private feedback has a rolling balance across aspects such as initiative and voice. User-defined hard limits remain separate. Chat context is bounded by character count, so the exact token requirement depends on your model. Keep character descriptions and memorized instructions concise on small-context setups.

Only select a provider you trust with the transmitted context. Provider credentials are sent as Bearer tokens. Changing a provider URL clears its stored key unless you supply a replacement. The app does not follow HTTP redirects to a different endpoint.

## Studio and provider decisions

Studio uses your selected image provider for decisions about clothing and explicitness. It adds no dress code or explicitness instructions to new requests. The app still requires fictional adults aged 21 or older, checks age-related terms in visual descriptions and requires permission for uploaded portraits. It validates file type and size. It does not inspect image pixels for content or guarantee that a provider has moderation enabled.

**Include saved wardrobe for this shot** starts on. Clear it to omit the saved outfit description, its notes and its separate reference photo for all subjects in the composition. This leaves the saved outfit unchanged. Profile details, likeness feedback and identity photos can still show or describe clothing. Use **Preview prompt** to inspect the exact positive prompt and selected references. ComfyUI previews also show the negative prompt used by the workflow.

New daily photos use the same prompt builder with each resident’s saved wardrobe. Daily photos remain optional. Existing jobs keep their original prompt and references, including on a manual retry. Compose a new shot to use the current template. The queue identifies recognized policy rejections without displaying raw error responses. The provider may report other errors with a generic status. Devotion does not automatically rewrite or resubmit a declined request.

## Photographic continuity

Each resident has a separate gallery. Open a solo photo and choose **Set primary** to make it the identity anchor. Add up to two further angles with **Add angle**. A primary stays fixed until you explicitly choose a replacement. A first successful solo image can initialize an empty identity. **Try a new face** makes a one-off image from the written description. Use Set primary only after review.

For likeness feedback, rate an individual image as a good match or needing correction. Type a short feature to preserve or avoid. The latest three annotated matches or corrections inform future prompts. Write “wider jaw” as a feature to avoid rather than “do not make the jaw wider.” Changes to the profile, rules and clothing do not replace existing identity photos.

Use **Wardrobe** to name and wear an outfit, keep fabric and color notes and select an optional clothing photo. Solo requests use identity references first, then the clothing reference if a slot is available. At a limit of three, three identity images use all slots. For a pair, the app supplies the two main anchors in left-to-right order and describes the outfits in text. It refuses to generate the pair if either primary is missing or the engine is set to accept only one reference. The same pair image appears in both galleries and cannot become a solo identity. Reference conditioning guides the model. It cannot guarantee a perfect match.

Use **Preview prompt** before generation. It works with the engine off. Select a different resident or composition and verify the thumbnails. A public event can also be staged using its room and participants. This transfers the cast and setting only. Conversation text never becomes a photo prompt.

## Local ComfyUI

The built-in workflow follows the FLUX.2 Klein reference-latent approach used by the existing Chroma project. Devotion has its own database and queue. It does not import Marinara credentials or change Chroma settings.

1. Start your existing ComfyUI instance and check its assets. In Devotion choose ComfyUI and set the server root, for example http://127.0.0.1:8188 for a standalone application on the same PC. Do not add /v1.
2. Enter the exact diffusion filename from your installed Klein setup. Expand the advanced section and match the encoder and VAE. The defaults are qwen_3_8b_fp8mixed.safetensors and flux2-vae.safetensors. The graph uses the flux2 loader, empty Flux2 latent, Flux2 scheduler, Euler sampler and four sampling steps by default. Use model-compatible settings.
3. Save, then **Test images**. This reads /object_info to check nodes and filenames. It consumes no image generation. Verify actual output separately with a single reference in Studio before increasing the reference limit. If you run out of GPU memory, try one reference and unload competing models from your GPU.
4. The server uploads selected files to /upload/image, submits /prompt, checks /history and downloads /view. Input files and outputs may stay in ComfyUI’s own directories. Inspect its queue if an operation times out. The app does not kill unrelated work on that server.

## Compatible image API

For a service that supports OpenAI-style image endpoints, use its base URL including /v1, image model ID, accepted reference count and key. Text-only requests use JSON /images/generations. Reference requests use multipart /images/edits with image for one reference or image[] for multiple. The expected result is data[0].b64_json containing PNG, JPEG or WebP. The adapter asks for 1024×1536 for one subject and 1536×1024 for pairs. URL-only results, arbitrary provider-specific schemas and endpoints without image editing are unsupported.

**Test images** checks /models, not a paid render. Some compatible providers lack this listing even if editing works. Check the service directly before spending credits. The app will not fall back to an unrelated provider, use the chat API key for photos or silently drop required pair references. A failure may still have consumed provider credits. Confirm provider status before retrying. Single-provider queue processing helps avoid simultaneous calls from this application.

The bundled example art was generated separately from the user-configured model adapters. Enabling a provider is necessary for fresh AI images. No hosted image API subscription, image model weights or image credentials are included.


## Rate-limit recovery

When any Devotion provider request receives HTTP 429, new requests using the same configured server origin and credential wait out the provider's Retry-After window. A missing or invalid header uses a 30-second local cooldown. A valid long wait is not shortened. Requests during the window settle with **Provider cooldown active; no request sent** rather than holding the worker; ordinary clock activity and other configured provider accounts can continue. There is no automatic retry or switch of model/provider. An optional writer failure keeps a valid primary decision with the existing local dialogue.

The cooldown uses monotonic real elapsed time, not accelerated estate time. The daily estate allowance counts decision plans, not provider HTTP calls or subscription charges. A request already in flight may finish or incur a charge. The cooldown tracks exact credentials per origin, not all credentials that may belong to one upstream subscription; check the provider's own quota. The bounded process-local cooldown history is not a durable billing ledger and resets on server restart. Restarting does not reset upstream limits. For manual retry, verify the provider first and wait for its stated window.
