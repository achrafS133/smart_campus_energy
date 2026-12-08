from pathlib import Path

REPS = [
    ("fit_big(s, eraser_pipeline())", "fit_big(s, eraser_pipeline(), cover=True)"),
    (
        'fit_big(s, shot_prefer("mlflow_ui_v2_2026-08-02.png", "mlflow_experiments.png"))',
        'fit_big(s, shot_prefer("mlflow_ui_v2_2026-08-02.png", "mlflow_experiments.png"), cover=True)',
    ),
    ('fit_big(s, shot("powerbi_overview.png"))', 'fit_big(s, shot("powerbi_overview.png"), cover=True)'),
    ("fit_big(s, cc)", "fit_big(s, cc, cover=True)"),
    (
        'fit_big(s, shot_prefer("brain_chat_v2_2026-08-02.png", "chatbot_campus_advisor.png"))',
        'fit_big(s, shot_prefer("brain_chat_v2_2026-08-02.png", "chatbot_campus_advisor.png"), cover=True)',
    ),
]

root = Path(__file__).resolve().parents[1] / "deliverables" / "presentation"
for name in ("build_presentation_soutenance_final.py", "build_presentation_um6p_v2.py"):
    path = root / name
    text = path.read_text(encoding="utf-8")
    for old, new in REPS:
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    print(f"fixed {name}")
