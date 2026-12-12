import os
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, send_from_directory, url_for
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.routing import BaseConverter

from pcfinder.catalog import Catalog
from pcfinder.search import MAX_QUERY, normalize_type, search

REPO_ROOT = Path(__file__).resolve().parent.parent


class TypeConverter(BaseConverter):
    regex = r"[A-Za-z]{2,3}-?\d+"


def create_app(data_dir: str | os.PathLike | None = None) -> Flask:
    if data_dir is None:
        data_dir = os.environ.get("PCFINDER_DATA_DIR") or REPO_ROOT / "data" / "devices"
    data_dir = Path(data_dir).resolve()

    app = Flask(__name__)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
    app.url_map.converters["type"] = TypeConverter
    app.config["DATA_DIR"] = data_dir

    catalog = Catalog.load(data_dir)
    app.extensions["catalog"] = catalog

    @app.context_processor
    def inject_catalog():
        return {"catalog": catalog}

    @app.route("/")
    def index():
        q = request.args.get("q", "")
        if not q.strip():
            return render_template("index.html", q="", results=None)

        results = search(catalog, q)
        if results.kind != "code" and len(results.devices) == 1:
            return redirect(url_for("device", type_code=results.devices[0].type_code), code=302)
        return render_template("index.html", q=q[:MAX_QUERY], results=results)

    @app.route("/device/<type:type_code>")
    def device(type_code: str):
        canonical = normalize_type(type_code) or type_code
        device = catalog.get(canonical)
        if device is None:
            abort(404)
        if type_code != device.type_code:
            return redirect(url_for("device", type_code=device.type_code), code=301)

        filter_text = request.args.get("filter", "")[:MAX_QUERY]
        needle = filter_text.lower()
        sections = []
        shown = 0
        anchored: set[str] = set()   # a code can be listed more than once; only its first visible row gets the id
        for section in device.sections:
            if needle:
                entries = [
                    entry for entry in section.entries
                    if needle in (entry.code + " " + entry.description).lower()
                ]
            else:
                entries = list(section.entries)
            if entries:
                rows = []
                for entry in entries:
                    rows.append((entry, entry.code not in anchored))
                    anchored.add(entry.code)
                sections.append((section.title, rows))
                shown += len(entries)

        return render_template(
            "device.html",
            device=device,
            sections=sections,
            filter=filter_text,
            shown=shown,
            total=device.code_count,
        )

    @app.route("/device/<type:type_code>.txt")
    def device_txt(type_code: str):
        canonical = normalize_type(type_code) or type_code
        device = catalog.get(canonical)
        if device is None:
            abort(404)
        return send_from_directory(
            app.config["DATA_DIR"],
            device.filename,
            mimetype="text/plain",
            as_attachment=True,
            download_name=f"{device.type_code}.txt",
        )

    @app.route("/devices")
    def devices():
        return render_template("devices.html")

    @app.route("/healthz")
    def healthz():
        response = app.response_class("ok", mimetype="text/plain")
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html"), 404

    return app


app = create_app()
