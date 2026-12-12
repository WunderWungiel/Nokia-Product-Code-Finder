# Operations

## Running without Docker

You need Python 3.14.

```sh
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/flask --app pcfinder.app run --debug
```

The site listens on `http://127.0.0.1:5000`. Set `PCFINDER_DATA_DIR` to read device files from another directory (default `data/devices`).

Run the tests:

```sh
.venv/bin/python -m unittest discover -s tests -t .
```

For production, use `gunicorn pcfinder.app:app`. It reads `gunicorn.conf.py` and listens on `127.0.0.1:8000`; change that with `GUNICORN_BIND` and `WEB_CONCURRENCY`.

## Docker

The site listens on `127.0.0.1:8080` (nginx). The stack has two services: `app` (gunicorn) and `proxy` (nginx). The app runs as UID 1000; set `APP_UID` and `APP_GID` to use another.

## Device files

Each device is one file in `data/devices/`, named `<Model words>_<TYPE>.txt`. A type designator (`[A-Z]{2,3}-[0-9]+`) never contains `_`, so the split is unambiguous:

```
808_PureView_RM-807.txt           ->  model "808 PureView", type "RM-807"
X2_DualSIM_(Normandy)_RM-1013.txt ->  model "X2 DualSIM (Normandy)"
```

- Parentheses hold an alternative name or codename. It is searchable and shown as-is.
- Variant suffixes such as `-00`, `-5` or `.1` stay in the name (`N9-00`, `E71-5`). Search strips them for family matches.
- A file whose name does not match is skipped with a warning. Two files with the same type designator stop the app with an error naming both.
- Contents may mix `CODE: description`, `CODE description`, `CODE_description` and bare `CODE` lines, with section headings, blank lines and tab indents.
