# Component integration testing

Integration scaffold for testing [dash-file-uploader](https://github.com/rakrsh/dash-file-uploader),
[dash-echartsx](https://github.com/rakrsh/dash-echartsx),
[dash-openlayers](https://github.com/rakrsh/dash-openlayers),
[dash-downloader](https://github.com/rakrsh/dash-downloader), and
[dash-streams](https://pypi.org/project/dash-streams/) together in one Dash
application, plus isolated example applications for each component.

## Example applications

- `examples/uploader_app.py`: isolated uploads, authorization, and file lifecycle
- `examples/echarts_app.py`: isolated chart construction and click callbacks
- `examples/openlayers_app.py`: isolated map, tile, vector, and click callbacks
- `examples/downloader_app.py`: isolated local-file and generated downloads
- `examples/streams_app.py`: isolated SSE log streaming and status telemetry
- `integration_app.py`: all five components in one application
- `integration_apps/logistics_app.py`: 365-day chart data and 1,200 vehicle map features
- `integration_apps/financial_app.py`: 2,160 market samples, 2,500 branch features, and generated CSV export
- `integration_apps/telemetry_app.py`: 5,000 telemetry samples, 3,000 sensor features, and binary download
- `integration_apps/unicode_audit_app.py`: Unicode filenames, regional labels, and international locations
- `integration_apps/resilience_app.py`: empty datasets, empty map features, and no-capacity uploader behavior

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
- Registration and serving of all five component JavaScript bundles.
- Browser mounting of the combined components without JavaScript runtime errors.
- SSE event delivery and `dash-streams` status/statistics callbacks.
- Passing uploader, chart-click, map-click, and downloader properties through Dash callbacks.
- The uploader's authorization check, upload/chunk/finalize/download lifecycle,
  and rejection of path-like filenames.
- Signed downloader descriptors, local-file streaming, byte ranges, invalid
  tickets, and generated in-memory downloads.

## Continuous integration

GitHub Actions runs the scaffold on pushes, pull requests, manual dispatch, and
three times daily at 00:17, 08:17, and 16:17 UTC. Each run upgrades from PyPI using
`requirements-test.txt` without version pins, so it tests the latest published
versions of all five components. A GitHub Actions matrix starts a separate job
for each component suite and a separate job for the combined integration suite,
keeping component tests isolated. The installed versions are printed in each
workflow job log.
