# Nokia Product Code Finder

A small Flask site that finds the product codes of Nokia phones. Type a model
name (`X7`, `Nokia N9`, `Lumia 920`), a type designator (`RM-696`, `rm696`) or
a product code (`059K394`) and get the matching device's code list.

There is no database. At startup the app reads every file in `data/devices/`
into memory, about 400 device lists and 30,000 codes. The pages are plain
server-rendered HTML with no JavaScript, so they also work in old Symbian and
S40 phone browsers.

## Filename convention

Each device is one file in `data/devices/`, named `<Model words>_<TYPE>.txt`.
A type designator never contains `_`, which makes the split unambiguous:

```
<Model words joined by _>_<TYPE>.txt      TYPE = [A-Z]{2,3}-[0-9]+
808_PureView_RM-807.txt      ->  model "808 PureView", type "RM-807"
X2_DualSIM_(Normandy)_RM-1013.txt -> model "X2 DualSIM (Normandy)"
```

- Parentheses hold an alternative name or codename. It is searchable and shown as-is.
- Variant suffixes such as `-00`, `-5` or `.1` stay in the name (`N9-00`, `E71-5`, `X7-00.1`). Search strips them for family matches.

A file whose name does not match this pattern (for example a `README` or
`.DS_Store`) is skipped with a warning at startup. Two files with the same type
designator stop the app with an error that names both files.

The contents may mix `CODE: description`, `CODE description`, `CODE_description`
and bare `CODE` lines, with section headings such as `Operators:` or `AMERICAS:`,
blank lines and tab indents.

## Adding a device

Drop a file named `<Model>_<TYPE>.txt` into `data/devices/` and restart the app.
When running from Docker, rebuild the image, because the data is copied into it:

```sh
docker compose up -d --build
```

## Running without Docker

You need Python 3.14.

```sh
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/flask --app pcfinder.app run --debug
```

The site then listens on `http://127.0.0.1:5000`. Set `PCFINDER_DATA_DIR` to
read the device files from another directory; it defaults to `data/devices`.

For production, use `gunicorn pcfinder.app:app`, which reads
`gunicorn.conf.py` and listens on `127.0.0.1:8000`. Put a reverse proxy in
front of it. Change the address with `GUNICORN_BIND` and the worker count with
`WEB_CONCURRENCY`.

## Tests

```sh
python -m unittest discover -s tests -t .
```

## Running with Docker

```sh
docker compose up -d --build --wait
```

The site listens on `127.0.0.1:8080` (nginx), which you can change with
`BIND_ADDRESS` and `PORT`. It is meant to sit behind your own reverse proxy
(with HTTPS). The stack has two services: `app` (gunicorn) and `proxy`
(nginx). The app runs as UID 1000; set `APP_UID` and `APP_GID` to use another.

```sh
docker compose down
```
