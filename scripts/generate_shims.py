"""
Regenerates shared_modules.json, the shims in dist and shared.js.

What the sources of the package import from the partially shared
libraries is added to the list. Names are never dropped, since compiled
components may import them; remove one by editing the list. With
--node-modules, the names of the libraries shared in full are read from
an installed copy, e.g. the build directory of `panel compile`:

    python scripts/generate_shims.py --node-modules <build-dir>/node_modules
"""

import argparse
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / 'src'))

from panel_material_ui._shims import (  # noqa: E402
    DIST_PATH,
    SHARED_JS_PATH,
    SHARED_MODULES_PATH,
    load_shared_modules,
    render_shared_js,
    render_shim,
    scan_partial_imports,
)

NODE_NAMES = r"""
const names = {}
for (const spec of JSON.parse(process.argv[1])) {
  const mod = await import(spec)
  names[spec] = Object.keys(mod).filter((name) => name !== "default" && /^[A-Za-z$][\w$]*$/.test(name) && mod[name] !== undefined).sort()
}
console.log(JSON.stringify(names))
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--node-modules', type=pathlib.Path)
    args = parser.parse_args()

    modules = load_shared_modules()
    for module, imports in scan_partial_imports(modules).items():
        modules[module]['imports'] = dict(sorted({**modules[module]['imports'], **imports}.items()))
    if args.node_modules:
        full = [module for module, entry in modules.items() if 'imports' not in entry]
        out = subprocess.run(
            ['node', '--input-type=module', '-e', NODE_NAMES, json.dumps(full)],
            cwd=args.node_modules.parent, check=True, capture_output=True, text=True
        ).stdout
        for module, names in json.loads(out).items():
            modules[module]['names'] = names

    SHARED_MODULES_PATH.write_text(json.dumps({'modules': modules}, indent=2) + '\n', encoding='utf-8')
    SHARED_JS_PATH.write_text(render_shared_js(modules), encoding='utf-8')
    for module, entry in modules.items():
        (DIST_PATH / entry['file']).write_text(render_shim(module, entry), encoding='utf-8')


if __name__ == '__main__':
    main()
