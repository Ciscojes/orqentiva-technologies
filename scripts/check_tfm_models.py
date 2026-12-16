"""Prueba real de extracción y generación con datos ficticios, sin claves externas."""
from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import llm

# Reserve a longer timeout for the CPU-only evaluation, keeping the app default intact.
llm.TIMEOUT_SECONDS = 90

menu = {"services": [{"id": 1, "name": "Corte"}], "team": [{"id": 2, "name": "Ana"}]}
fields = llm.extract("Quiero un corte con Ana el 2027-01-15 a las 10:00", menu, date(2027, 1, 10), "es")
print("Extracción", fields)
answers = []
for hours in (24, 48):
    sources = [{"id": "p1", "title": "Cancelaciones", "paragraph": 1,
                "quote": f"Para cancelar, avisa con {hours} horas de anticipación."}]
    result = llm.answer_from_sources("¿Con cuánta anticipación puedo cancelar?", sources, "es")
    print("Política", hours, result)
    answers.append(bool(result and result["answer"] and str(hours) in result["answer"]
                        and result["source_ids"] == ["p1"]))
assert fields.get("service_id") == 1 and fields.get("professional_id") == 2
assert "name" not in fields, "No se proporcionó nombre del cliente"
assert all(answers)

# Verify the combined graph as well. Explicit dates are resolved by the date rules.
from app.services.chat import Turn, interpret
state = {"turn": Turn(message="Quiero un corte con Ana el 2027-01-15 a las 10:00"),
         "menu": {"services": menu["services"], "team": [{**menu["team"][0], "service_ids": [1]}]},
         "today": date(2027, 1, 10), "hints": fields}
draft = interpret(state)["draft"]
print("Reglas y modelo", draft.day, draft.clock, draft.service_id, draft.professional_id)
assert draft.day == date(2027, 1, 15) and draft.clock == "10:00"
assert draft.service_id == 1 and draft.professional_id == 2 and not draft.name
