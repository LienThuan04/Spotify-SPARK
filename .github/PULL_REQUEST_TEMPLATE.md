## Summary

<!-- Describe what changed and why. -->

## Related Issue

<!-- Link any issue, e.g. Closes #123 -->

## Verification Checklist

- [ ] `TESTING=true SPOTIFY_CLIENT_ID=test_client_id SPOTIFY_SECRET_ID=test_secret_id BASE_URL=https://example.test PYTHONPATH=. pytest tests/ -q` passes
- [ ] `node --test tests/test_builder.js` passes
- [ ] SVG previews checked if any theme, equalizer, or Card Studio template changed
- [ ] Confirmed no `.env`, Firebase service-account JSON, or Spotify secrets are included
