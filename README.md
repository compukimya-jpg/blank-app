# Bağ Laboratuvarı / صراع الروابط

A separate tabletop game MVP with a playable Streamlit prototype, a deterministic rules engine, bilingual rulebooks, and seeded simulations.

## التشغيل

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## الاختبارات

```bash
python -m unittest discover -s tests -v
```

## المحاكاة

```bash
python -m game.simulation --games 100 --seed 42 --level 2
```

## الوثائق

- [الدليل العربي](docs/game/RULES_AR.md)
- [Türkçe kurallar](docs/game/RULES_TR.md)
- [سجل إغلاق الفجوات](docs/game/CLOSURE_AR.md)
- [كشف المكونات](docs/game/COMPONENTS.md)
- [المراجع العلمية](docs/game/SCIENCE.md)

## البنية

- `game/data.py`: المصدر المرجعي للموارد والدول والتفاعلات والبطاقات.
- `game/engine.py`: محرك القواعد والحالات والفوز.
- `game/simulation.py`: محاكاة ببذور ثابتة.
- `tests/`: اختبارات الوحدات.
- `docs/game/`: القواعد ثنائية اللغة وملفات الإغلاق والإنتاج.

النسخة الحالية نموذج أولي للاختبار، وليست مواصفات إنتاج تجاري نهائية.
