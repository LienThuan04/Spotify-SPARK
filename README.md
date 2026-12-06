<p align="center"><img src="api/templates/_builder/icon.svg" width="112" alt="Spotify-SPARK icon: a cosmic flame with an equalizer badge" /></p>

# Spotify-SPARK

[![CI](https://github.com/LienThuan04/Spotify-SPARK/actions/workflows/ci.yml/badge.svg)](https://github.com/LienThuan04/Spotify-SPARK/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-1db954.svg)](LICENSE)

**SPARK** is the Spotify Presence Activity Render Kit: SVG cards of what is playing on Spotify, for GitHub profiles. Maintained by [LianHarman(LienThuan04)](https://github.com/LienThuan04). 15 layouts, 19 animated equalizers, rendered as plain SVG so they work inside any README.

<p align="center">
  <img src="https://spotify-spark.vercel.app/api/view?uid=316jq374l35difgshqzgcymbjolu&amp;theme=spotify-card&amp;eq_style=iso" width="49%" alt="theme=spotify-card&amp;eq_style=iso" />
  <img src="https://spotify-spark.vercel.app/api/view?uid=316jq374l35difgshqzgcymbjolu&amp;theme=spotify-vinyl" width="49%" alt="theme=spotify-vinyl" />
</p>

<sub>Live cards from the maintainer's account — they show what is playing right now.</sub>

## Quick start

1. Connect your Spotify account:

   [<img src="/img/btn-spotify.png">](https://spotify-spark.vercel.app/api/login)

2. **Card Studio** opens. Pick a layout, an equalizer, colors and playback options while watching a live preview.
3. Copy the Markdown or HTML and paste it into your profile `README.md`:

```html
<a href="https://spotify-spark.vercel.app/api/view?uid=YOUR_UID&amp;redirect=true">
  <img src="https://spotify-spark.vercel.app/api/view?uid=YOUR_UID&amp;theme=spotify-card&amp;eq_style=bars" alt="Spotify Now Playing" />
</a>
```

> **Seeing `403 - The user is not registered for this application`?**
> This deployment runs in Spotify Development Mode, so only registered users can connect.
> You have two options:
>
>    1. **Self-deploy (recommended, free)** — fork this repo, create your own Spotify app in the
>       [Spotify Developer Dashboard](https://developer.spotify.com/dashboard), and deploy with your own
>       `SPOTIFY_CLIENT_ID` / `SPOTIFY_SECRET_ID` (plus optional server-side `KV_REST_API_URL` /
>       `KV_REST_API_TOKEN` as a live-first fallback store during Spotify `429`/timeout errors, or `PROFILE_STORE=off` to disable it). Your app, your users. See
>       [Development](https://github.com/LienThuan04/Spotify-SPARK/wiki#development).
> 2. **Request access** — email [lienthuan2004@gmail.com](mailto:lienthuan2004@gmail.com) with the
>    subject `Spotify-SPARK access request` and include:
>    - your name,
>    - the email address of your Spotify account.
>
>    Your address is only used to register you in the Spotify app's User Management so you can log in.
>    Please allow some time for manual approval.

## Documentation

Everything else lives on one [wiki page](https://github.com/LienThuan04/Spotify-SPARK/wiki) so this page stays short:

| Page | Contents |
|---|---|
| [Card Studio](https://github.com/LienThuan04/Spotify-SPARK/wiki#card-studio) | Build your card step by step |
| [Themes](https://github.com/LienThuan04/Spotify-SPARK/wiki#themes) | 15 layouts with sizes and live previews |
| [Equalizer styles](https://github.com/LienThuan04/Spotify-SPARK/wiki#equalizer-styles) | 19 animations, including 3D styles |
| [Options](https://github.com/LienThuan04/Spotify-SPARK/wiki#options) | Every URL parameter with defaults and previews |
| [Development](https://github.com/LienThuan04/Spotify-SPARK/wiki#development) | Self-hosting on Vercel, Firebase setup, running tests |

## Feedback and ideas

More themes and features are still in development. Have an idea for a theme or a feature? Send it to me on [my website](https://lianharman.netlify.app) or through [my GitHub profile](https://github.com/LienThuan04). Card Studio links there too: the **Coming soon** tile under the themes and **Suggest a theme or feature** in the footer.

## Contributing

Bugs and ideas go to [Issues](https://github.com/LienThuan04/Spotify-SPARK/issues). Development setup is in the [Development wiki page](https://github.com/LienThuan04/Spotify-SPARK/wiki#development).

Known bug: local files (not from Spotify's catalogue) can return a 404/500 card.

## Icon

The app icon ([api/templates/_builder/icon.svg](api/templates/_builder/icon.svg), inlined as Card Studio's favicon and header logo) is original artwork inspired by the owner's avatar: a cosmic flame rising from a spiked collar, here shading from purple to green, with an equalizer badge. It does not reproduce Spotify's logo or any other product's mark.

## License

MIT — see [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
