import json
import urllib.request
from datetime import date
from pathlib import Path

PACKAGES = [
    "easyfeatureselection",
    "featuretransfer",
    "random_points",
    "qgisfmeformconnector",
    "qgisfmeformalgorithm",
    "geoserverconnector",
    "qgisfmeflowconnector",
    "geoinbox",
]

OUT = Path("docs/data/history.json")
RELEASES_OUT = Path("docs/data/releases.json")


def fetch_plugin(package):
    url = f"https://plugins.qgis.org/plugins/{package}/json"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def take_snapshot(plugins):
    return {
        "date": date.today().isoformat(),
        "plugins": {pkg: data["downloads"] for pkg, data in plugins.items()},
    }


def write_releases(plugins):
    releases = {
        "fetched": date.today().isoformat(),
        "plugins": {
            pkg: [
                {
                    "version": v["version"],
                    "date": v["upload_datetime"][:10],
                    "experimental": v["experimental"],
                    "downloads": v["downloads"],
                }
                for v in sorted(
                    data["versions"], key=lambda v: v["upload_datetime"], reverse=True
                )
            ]
            for pkg, data in plugins.items()
        },
    }
    text = json.dumps(releases, indent=2)
    RELEASES_OUT.write_text(text)
    RELEASES_OUT.with_suffix(".js").write_text(f"const RELEASES = {text};\n")


def write_history(history):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(history, indent=2)
    OUT.write_text(text)
    OUT.with_suffix(".js").write_text(f"const HISTORY = {text};\n")


def main():
    plugins = {pkg: fetch_plugin(pkg) for pkg in PACKAGES}
    history = json.loads(OUT.read_text()) if OUT.exists() else []
    snap = take_snapshot(plugins)
    history = [h for h in history if h["date"] != snap["date"]] + [snap]
    write_history(history)
    write_releases(plugins)
    print(f"snapshot {snap['date']}: {snap['plugins']}")


if __name__ == "__main__":
    main()
