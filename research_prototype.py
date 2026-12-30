import signal
import threading
from types import FrameType

import gradio as gr

SYNTHETIC_CASES = {
    "SYNTHETIC-001": {
        "age_years": 52,
        "systolic_blood_pressure_mmHg": 126,
        "total_cholesterol_mg_dl": 190,
        "hdl_cholesterol_mg_dl": 48,
        "smoking_status": "No (fictional example)",
        "diabetes_status": "No (fictional example)",
    },
    "SYNTHETIC-002": {
        "age_years": 61,
        "systolic_blood_pressure_mmHg": 142,
        "total_cholesterol_mg_dl": 218,
        "hdl_cholesterol_mg_dl": 39,
        "smoking_status": "Yes (fictional example)",
        "diabetes_status": "Yes (fictional example)",
    },
}


def describe_synthetic_case(case_id: str | None) -> str:
    case = SYNTHETIC_CASES.get(case_id or "")
    if case is None:
        return "Choose one of the built-in synthetic examples."

    fields = "\n".join(
        f"- **{name.replace('_', ' ').capitalize()}:** {value}"
        for name, value in case.items()
    )
    return (
        f"### {case_id} — synthetic example only\n\n"
        f"{fields}\n\n"
        "These illustrative fields are not an approved model input set. "
        "No risk estimate or clinical interpretation is generated."
    )


def create_research_interface() -> gr.Blocks:
    with gr.Blocks(
        title="Cardiovascular Risk Research Sandbox",
        theme=gr.themes.Soft(primary_hue="teal", secondary_hue="blue"),
        analytics_enabled=False,
    ) as demo:
        gr.Markdown(
            """
            # Cardiovascular Risk Research Sandbox

            **Research scaffold only — not for clinical use.** This page uses
            built-in fictional examples. It does not accept patient information,
            calculate risk, diagnose, or recommend treatment. Do not use it to
            make healthcare decisions.
            """
        )
        gr.Markdown(
            """
            ## Candidate research question

            Explore whether a cardiologist-selected method can estimate a
            defined first cardiovascular event within 10 years for adults in
            India without known cardiovascular disease. This candidate scope
            still requires clinician approval and a precise event definition.
            """
        )
        with gr.Row():
            with gr.Column():
                case_selector = gr.Dropdown(
                    choices=list(SYNTHETIC_CASES),
                    label="Built-in fictional example",
                    value="SYNTHETIC-001",
                    interactive=True,
                )
                case_output = gr.Markdown(
                    value=describe_synthetic_case("SYNTHETIC-001")
                )
            with gr.Column():
                gr.Markdown(
                    """
                    ## Readiness

                    - **Event definition:** Pending cardiologist approval
                    - **Prediction method:** Not selected
                    - **Data:** Fictional examples only; no approved outcome dataset
                    - **Validation:** Not performed
                    - **Risk estimate:** Not available
                    - **Patient use:** Disabled

                    The displayed fields are illustrative placeholders, not a
                    proposed or approved set of model inputs. This app runs
                    locally and does not call Groq or ElevenLabs.
                    """
                )

        case_selector.change(
            fn=describe_synthetic_case,
            inputs=case_selector,
            outputs=case_output,
            api_name=False,
            show_api=False,
        )

    return demo


def main() -> None:
    demo = create_research_interface()
    shutdown_requested = threading.Event()
    previous_sigint_handler = signal.getsignal(signal.SIGINT)

    def request_shutdown(_signum: int, _frame: FrameType | None) -> None:
        shutdown_requested.set()

    signal.signal(signal.SIGINT, request_shutdown)
    server_started = False
    try:
        demo.launch(
            server_name="127.0.0.1",
            server_port=7861,
            share=False,
            show_api=False,
            show_error=False,
            prevent_thread_lock=True,
        )
        server_started = True
        print("Research sandbox running locally at http://127.0.0.1:7861")
        print("Press Ctrl+C once to stop.")
        shutdown_requested.wait()
    finally:
        try:
            if server_started:
                demo.close()
        finally:
            signal.signal(signal.SIGINT, previous_sigint_handler)

 
if __name__ == "__main__":
    main()
