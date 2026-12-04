import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "app"))
from core.textos import leer_lista_pegada, normalizar_telefono, info_segmentos, quitar_acentos, formato_nombre, aplicar_plantilla

def test_telefonos():
    casos = {"5512345678": "+525512345678", "55 1234 5678": "+525512345678", "(55) 1234-5678": "+525512345678",
             "+52 55 1234 5678": "+525512345678", "52 5512345678": "+525512345678", "+521 55 1234 5678": "+525512345678",
             "044 55 1234 5678": "+525512345678", "5512345678.0": "+525512345678",
             "12345": None, "": None, "0512345678": None}
    for e, s in casos.items():
        assert normalizar_telefono(e) == s, (e, normalizar_telefono(e))

def test_pegado_excel():
    t = "Nombre\tCorreo\tTeléfono\nJUAN PÉREZ DE LA CRUZ\tJuan.Perez@Gmail.com \t55 1234 5678\nAna López\tana@x\t123\n\n"
    r = leer_lista_pegada(t)
    assert r["encabezado_omitido"]
    f = r["filas"]
    assert len(f) == 2
    assert f[0] == {"nombre": "Juan Pérez de la Cruz", "correo": "juan.perez@gmail.com", "correo_ok": True,
                    "telefono": "+525512345678", "telefono_original": "55 1234 5678", "telefono_ok": True}
    assert not f[1]["correo_ok"] and not f[1]["telefono_ok"]

def test_columnas_en_otro_orden_y_apellidos_separados():
    t = "5598765432\tMARIA\tGARCIA\tmaria@correo.mx"
    f = leer_lista_pegada(t)["filas"][0]
    assert f["nombre"] == "Maria Garcia" and f["correo"] == "maria@correo.mx" and f["telefono"] == "+525598765432"

def test_sms():
    assert quitar_acentos("Hola José, año próximo ¿sí?") == "Hola Jose, año proximo ¿si?"
    assert info_segmentos("a" * 160)["segmentos"] == 1
    assert info_segmentos("a" * 161)["segmentos"] == 2
    assert info_segmentos("á")["codificacion"] == "Unicode"
    assert aplicar_plantilla("Hola {primer_nombre} {x}", {"nombre": "Juan Pérez"}) == "Hola Juan {x}"
    assert aplicar_plantilla("<p>{nombre}</p>", {"nombre": "A<b>"}, escapar_html=True) == "<p>A&lt;b&gt;</p>"

if __name__ == "__main__":
    for n, fn in list(globals().items()):
        if n.startswith("test_"):
            fn(); print("OK", n)
