"""Строит все UML-диаграммы игры в docs/uml/out (нужны Graphviz `dot` и mermaid-cli `mmdc`)."""
import importlib
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
for mod in sys.argv[1:] or ["uml_usecase", "uml_class", "uml_object", "uml_state", "uml_activity", "uml_sequence"]:
    try:
        m = importlib.import_module(mod)
    except ModuleNotFoundError:
        print("пропускаю (нет модуля):", mod)
        continue
    m.build()
    print("готово:", mod)
