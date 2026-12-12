# Nokia Product Code Finder

A small Flask site that finds the product codes of Nokia phones. Search by model (`X7`, `Lumia 920`), type designator (`RM-696`) or product code (`059K394`). The pages are plain server-rendered HTML with no JavaScript, so they work in old Symbian and S40 browsers.

There is no database. At startup the app reads every file in `data/devices/` into memory.

## Quick start with Docker

```sh
cp .env.example .env
docker compose up -d --build --wait
```

Open [the local site](http://127.0.0.1:8080/) once `app` and `proxy` are healthy. Change the listener with `BIND_ADDRESS` and `PORT` in `.env`. For a public deployment, put the stack behind your HTTPS reverse proxy. Stop it with `docker compose down`.

## Adding a device

Drop a file named `<Model>_<TYPE>.txt` (for example `808_PureView_RM-807.txt`) into `data/devices/` and restart the app, or rebuild the image when using Docker.

## More documentation

- [Local development and tests](docs/operations.md#running-without-docker)
- [Device file format](docs/operations.md#device-files)
