import csv
import logging

import gradio as gr
import pandas as pd

from coldsignal.pipeline import run as pipeline_run

logger = logging.getLogger(__name__)

_COLUMNS = ["URL", "Company", "Signal", "Subject", "Email Body", "Status", "Error"]


async def process_urls(urls_text: str, csv_file) -> tuple:
    """Process URLs and return table, status, dropdown choices, and emails dict."""
    urls: list[str] = []

    if csv_file is not None:
        with open(csv_file) as f:
            reader = csv.DictReader(f)
            urls = [row["url"] for row in reader if "url" in row and row["url"].strip()]
    elif urls_text.strip():
        urls = [u.strip() for u in urls_text.strip().splitlines() if u.strip()]

    if not urls:
        empty_df = pd.DataFrame(columns=_COLUMNS)
        return empty_df, "No URLs provided.", gr.update(choices=[], value=None), {}

    rows = []
    emails: dict[str, str] = {}

    for url in urls:
        result = await pipeline_run(url)
        company = result.get("company_name", url)
        subject = result.get("subject") or ""
        body = result.get("body") or ""

        # Full formatted email for preview
        if subject or body:
            emails[company] = f"Subject: {subject}\n\n{body}" if subject else body

        rows.append(
            {
                "URL": result["url"],
                "Company": company,
                "Signal": result.get("signal") or "",
                "Subject": subject,
                "Email Body": body,
                "Status": result["status"],
                "Error": result.get("error") or "",
            }
        )

    df = pd.DataFrame(rows, columns=_COLUMNS)
    companies = list(emails.keys())
    first = companies[0] if companies else None

    return (
        df,
        f"Done — processed {len(urls)} URL(s).",
        gr.update(choices=companies, value=first),
        emails,
    )


def show_email(company: str, emails: dict) -> str:
    """Return the full formatted email for the selected company."""
    return emails.get(company, "No email available for this company.")


def export_csv(df: pd.DataFrame) -> str:
    path = "/tmp/coldsignal_export.csv"
    df.to_csv(path, index=False)
    return path


def build_ui() -> gr.Blocks:
    with gr.Blocks(title="ColdSignal", theme=gr.themes.Soft()) as demo:
        gr.Markdown(
            "# ColdSignal\n"
            "**Signal-based cold email generator.** "
            "Paste company URLs (one per line) or upload a CSV with a `url` column."
        )

        with gr.Row():
            with gr.Column(scale=1):
                urls_input = gr.Textbox(
                    label="Company URLs — one per line",
                    placeholder="https://stripe.com\nhttps://vercel.com",
                    lines=8,
                )
                csv_input = gr.File(
                    label="Or upload CSV (must have a 'url' column)",
                    file_types=[".csv"],
                )
                run_btn = gr.Button("Generate Emails", variant="primary", size="lg")

        status_box = gr.Textbox(label="Status", interactive=False)

        # Results table — unchanged
        results_table = gr.Dataframe(headers=_COLUMNS, interactive=False, wrap=True)

        with gr.Row():
            export_btn = gr.Button("Export to CSV")
            export_file = gr.File(label="Download CSV")

        # Email preview section
        gr.Markdown("---\n### Email Preview")
        company_dropdown = gr.Dropdown(
            label="Select a company to preview its email",
            choices=[],
            interactive=True,
        )
        email_preview = gr.Textbox(
            label="Full Email",
            lines=16,
            interactive=False,
            placeholder="Select a company above to see its email here.",
        )

        # State to hold emails dict across interactions
        emails_state = gr.State({})

        run_btn.click(
            fn=process_urls,
            inputs=[urls_input, csv_input],
            outputs=[results_table, status_box, company_dropdown, emails_state],
        )

        company_dropdown.change(
            fn=show_email,
            inputs=[company_dropdown, emails_state],
            outputs=[email_preview],
        )

        export_btn.click(
            fn=export_csv,
            inputs=[results_table],
            outputs=[export_file],
        )

    return demo


if __name__ == "__main__":
    ui = build_ui()
    ui.launch(server_name="0.0.0.0", server_port=7860)
