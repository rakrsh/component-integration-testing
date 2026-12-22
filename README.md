# Component integration testing

Integration scaffold for testing [dash-file-uploader](https://github.com/rakrsh/dash-file-uploader),
[dash-echartsx](https://github.com/rakrsh/dash-echartsx), and
[dash-openlayers](https://github.com/rakrsh/dash-openlayers) together in one
Dash application.

## Run locally

Use Python 3.12 or newer:

```shell
python -m pip install --upgrade -r requirements-test.txt
python -m playwright install chromium
python -m pytest
```

The test app is in [integration_app.py](integration_app.py). Its uploader
authorization uses a test-only request header and temporary storage; do not
use this app as a production upload configuration.

The integration tests cover:

- Component construction and combined Dash layout serialization.
- Registration and serving of all three component JavaScript bundles.
- Browser mounting of all three components without JavaScript runtime errors.
- Passing uploader, chart-click, and map-click properties through Dash callbacks.
- The uploader's authorization check, upload/chunk/finalize/download lifecycle,
  and rejection of path-like filenames.

## Continuous integration

GitHub Actions runs the scaffold on pushes, pull requests, manual dispatch, and
twice daily at 00:17 and 12:17 UTC. Each run upgrades from PyPI using
`requirements-test.txt` without version pins, so it tests the latest published
versions of all three components. The installed versions are printed in the
workflow log.
