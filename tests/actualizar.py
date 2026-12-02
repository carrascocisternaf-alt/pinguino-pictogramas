"""Prueba el botón "Actualizar" de la copia instalada (file://), sin internet real.

Abre dist/Pinguino_Pictogramas.html como archivo local, simula que en el link
publicado hay una versión 9.9.9 y comprueba: aviso de versión nueva, descarga,
que abra la nueva, que sin internet siga abriendo, y "Volver a la versión instalada".
Uso: python build.py && python tests/actualizar.py
"""
import asyncio, json, pathlib, re, sys
from playwright.async_api import async_playwright

DIST = pathlib.Path(__file__).resolve().parent.parent / "dist"
OFICIAL = "https://carrascocisternaf-alt.github.io/pinguino-pictogramas/"

async def main():
    html = (DIST / "Pinguino_Pictogramas.html").read_text(encoding="utf-8")
    v = re.search(r"var VERSION='([^']+)'", html).group(1)
    nueva = html.replace(f"var VERSION='{v}'", "var VERSION='9.9.9'").replace(f"var MIA='{v}'", "var MIA='9.9.9'")
    nueva = nueva.replace("<h1>Pictogramas</h1>", "<h1>Pictogramas</h1><i id=marcaNueva></i>")
    assert nueva.count("9.9.9") == 2
    fallas, errs = [], []
    hay_red = {"on": True}
    async def red(route):
        if not hay_red["on"]: return await route.abort()
        u = route.request.url
        cors = {"Access-Control-Allow-Origin": "*"}
        if "version.json" in u: return await route.fulfill(status=200, headers=cors, content_type="application/json", body=json.dumps({"version": "9.9.9"}))
        if "Pinguino_Pictogramas.html" in u: return await route.fulfill(status=200, headers=cors, content_type="text/html", body=nueva)
        return await route.abort()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 1280, "height": 900})
        await ctx.route(OFICIAL + "**", red)
        await ctx.route(re.compile(r"https://(?!carrascocisternaf-alt).*"), lambda r: r.abort())
        pg = await ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)))
        url = (DIST / "Pinguino_Pictogramas.html").as_uri()
        await pg.goto(url)
        await pg.wait_for_function("()=>document.getElementById('bUpd').classList.contains('nueva')", timeout=5000)
        t = await pg.inner_text("#bUpd")
        if "9.9.9" not in t: fallas.append(f"no avisa versión nueva: {t!r}")
        await pg.click("#bUpd")
        await pg.wait_for_selector("#marcaNueva", state="attached", timeout=8000)
        await pg.wait_for_timeout(400)
        st = await pg.evaluate("""()=>({n:document.querySelectorAll('#bUpd').length, ars:__PICT.ARS.length,
            ver:document.getElementById('acVer').textContent, volver:!document.getElementById('bVolver').hidden,
            boot:localStorage.getItem('pict_app_boot'), h1:document.querySelectorAll('h1').length})""")
        if st["n"] != 1 or st["h1"] != 1: fallas.append(f"quedó la versión vieja también en pantalla: {st}")
        if st["ars"] < 100: fallas.append(f"la nueva no cargó el catálogo: {st}")
        if not st["ver"].startswith("9.9.9") or not st["volver"]: fallas.append(f"no muestra versión actualizada: {st}")
        if st["boot"] is not None: fallas.append("contador de arranque no se limpió")
        # botón sobre la versión nueva: ya está al día
        await pg.click("#bUpd"); await pg.wait_for_timeout(800)
        if "Ya tienes" not in await pg.inner_text("body"): fallas.append("no dice que ya está al día")
        # sin internet sigue abriendo la nueva
        hay_red["on"] = False
        await pg.reload(); await pg.wait_for_timeout(600)
        if not await pg.query_selector("#marcaNueva"): fallas.append("sin internet no abrió la versión descargada")
        # escribir en un campo y que funcione la herramienta
        await pg.fill("#rx", "1 comp c/12 hrs") if await pg.query_selector("#rx") else None
        # volver a la instalada
        await pg.click("[data-tab=ajus]") if await pg.query_selector("[data-tab=ajus]") else None
        await pg.click("#bVolver"); await pg.wait_for_timeout(800)
        st2 = await pg.evaluate("()=>({m:!!document.getElementById('marcaNueva'),v:document.getElementById('acVer').textContent,k:localStorage.getItem('pict_app_v1')})")
        if st2["m"] or not st2["v"].startswith(v) or st2["k"]: fallas.append(f"no volvió a la instalada: {st2}")
        # sin internet: el botón no rompe nada
        await pg.click("#bUpd"); await pg.wait_for_timeout(800)
        if "Sin conexión" not in await pg.inner_text("body"): fallas.append("sin internet no avisa")
        # pendrive más nuevo que la descargada: gana la del pendrive
        await pg.evaluate("()=>localStorage.setItem('pict_app_v1',JSON.stringify({v:'1.0.0',html:'<html><body>VIEJA</body></html>'}))")
        await pg.reload(); await pg.wait_for_timeout(500)
        if "VIEJA" in await pg.inner_text("body") or await pg.evaluate("()=>localStorage.getItem('pict_app_v1')"): fallas.append("abrió una versión más vieja que la instalada")
        # una descargada que no logra abrir: a la tercera vuelve sola a la instalada
        await pg.evaluate("()=>localStorage.setItem('pict_app_v1',JSON.stringify({v:'99.0.0',html:'<html><body>ROTA</body></html>'}))")
        for _ in range(3): await pg.reload(); await pg.wait_for_timeout(300)
        if "ROTA" in await pg.inner_text("body"): fallas.append("una versión rota queda pegada")
        await b.close()
    errs = [e for e in errs if "Failed to fetch" not in e]
    if errs: fallas.append(f"errores de JavaScript: {errs}")
    if fallas:
        print("FALLAS:\n" + "\n".join("  - " + f for f in fallas)); sys.exit(1)
    print(f"OK: actualizar {v} → 9.9.9, sin internet, volver a la instalada y protección ante versión rota.")

asyncio.run(main())
