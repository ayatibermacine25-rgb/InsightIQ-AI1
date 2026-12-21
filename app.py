import os
import io
from flask import send_file
from modules.reports import (
    generate_report,
    save_report,
    get_report_history,
    get_report_by_id
)
from modules.ai_assistant import generate_response
from modules.pdf_intelligence import analyze_pdf
import requests
from modules.research import conduct_research
import json
from modules.competitor_monitoring import monitor_competitors
import plotly.express as px
import plotly.utils
from modules.website_analyzer import analyze_website
from flask import Flask, render_template, request
from modules.data_analyzer import (
    load_dataset,
    analyze_dataframe,
    clean_dataframe
)
from modules.comparison import compare_websites
from modules.company_research import analyze_company
from modules.seo_analyzer import analyze_seo
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024


app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)

@app.route("/")
def home():
    reports = get_report_history()

    return render_template(
        "dashboard.html",
        reports=reports[:5],
        total_reports=len(reports)


    )



@app.route("/analyzer", methods=["GET", "POST"])
def analyzer():
    result = None
    error = None
    chart_json = None

    if request.method == "POST":
        uploaded_file = request.files.get("file")

        if not uploaded_file or not uploaded_file.filename:
            error = "Please select a file first."

        else:
            try:
                df = load_dataset(uploaded_file)

                cleaning_method = request.form.get(
                    "cleaning_method", "none"
                )

                remove_duplicates = (
                    request.form.get("remove_duplicates") == "yes"
                )

                cleaning_summary = None

                if cleaning_method != "none" or remove_duplicates:
                    df, cleaning_summary = clean_dataframe(
                        df,
                        cleaning_method,
                        remove_duplicates
                    )

                # Export cleaned data
                action = request.form.get("action", "analyze")

                if action == "export_csv":
                    output = io.BytesIO()
                    output.write(
                        df.to_csv(index=False).encode("utf-8-sig")
                    )
                    output.seek(0)

                    return send_file(
                        output,
                        mimetype="text/csv",
                        as_attachment=True,
                        download_name="insightiq_cleaned_data.csv"
                    )

                if action == "export_excel":
                    output = io.BytesIO()
                    df.to_excel(output, index=False)
                    output.seek(0)

                    return send_file(
                        output,
                        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        as_attachment=True,
                        download_name="insightiq_cleaned_data.xlsx"
                    )

                (
                    statistics,
                    preview,
                    numeric,
                    outliers,
                    correlations,
                    insights
                ) = analyze_dataframe(df)

                result = {
                    "statistics": statistics,
                    "preview": preview,
                    "outliers": outliers,
                    "correlations": correlations,
                    "insights": insights,
                    "cleaning": cleaning_summary
                }

                if not numeric.empty:
                    column = numeric.columns[0]

                    fig = px.histogram(
                        df,
                        x=column,
                        title=f"Distribution of {column}",
                        template="plotly_dark"
                    )

                    chart_json = json.dumps(
                        fig,
                        cls=plotly.utils.PlotlyJSONEncoder
                    )

            except Exception as exc:
                error = str(exc)

    return render_template(
        "analyzer.html",
        result=result,
        error=error,
        chart_json=chart_json
    )

@app.route("/pdf", methods=["GET", "POST"])
def pdf_intelligence():
    result = None
    error = None

    if request.method == "POST":
        uploaded_file = request.files.get("pdf_file")

        if not uploaded_file or not uploaded_file.filename:
            error = "Please select a PDF file."

        elif not uploaded_file.filename.lower().endswith(".pdf"):
            error = "Only PDF files are supported."

        else:
            try:
                result = analyze_pdf(uploaded_file)

                if not result["text"].strip():
                    error = "No readable text found in this PDF."
                    result = None

            except Exception as exc:
                error = f"Could not read this PDF: {exc}"

    return render_template(
        "pdf.html",
        result=result,
        error=error
    )


@app.route("/health")
def health():
    return {
        "status": "ok",
        "application": "InsightIQ AI"
    }


@app.route("/website", methods=["GET", "POST"])
def website_analyzer():
    result = None
    error = None

    if request.method == "POST":
        url = request.form.get("url", "").strip()

        if not url:
            error = "Please enter a website URL."
        else:
            try:
                result = analyze_website(url)
            except Exception as exc:
                error = str(exc)

    return render_template(
        "website.html",
        result=result,
        error=error
    )

@app.route("/website/report", methods=["POST"])
def generate_website_report():

    url = request.form.get("url", "").strip()

    try:
        # Re-analyze the website to obtain fresh results
        result = analyze_website(url)

        # Build findings from actual analysis
        findings = f"""
Website URL: {result['url']}

Website Title: {result['title']}

Meta Description: {result['description']}

HTTP Status: {result['status_code']}

Total Words: {result['words_count']}

Total Links: {result['links_count']}

Total Images: {result['images_count']}

H1 Headings: {len(result['h1'])}

H2 Headings: {len(result['h2'])}

Content Length: {result['content_length']} characters

Most Common Words:
{', '.join(word + ' (' + str(count) + ')' for word, count in result['common_words'])}
"""

        # Generate recommendations based on actual results
        recommendations = []

        if result["title"] == "No title found":
            recommendations.append("Add a descriptive page title.")

        if result["description"] == "No description found":
            recommendations.append("Add a meta description.")

        if not result["h1"]:
            recommendations.append("Add an H1 heading to the page.")

        if len(result["h1"]) > 1:
            recommendations.append("Review the page structure and use one main H1 heading.")

        if result["images_count"] == 0:
            recommendations.append("Consider adding relevant images.")

        if result["words_count"] < 300:
            recommendations.append("Consider adding more useful page content.")

        if not recommendations:
            recommendations.append(
                "No major basic structure issues were detected. "
                "Continue improving content quality and user experience."
            )

        recommendations_text = "\n".join(
            "- " + item for item in recommendations
        )

        title = "Website Analysis Report"

        content, mimetype, filename = generate_report(
            title,
            "InsightIQ AI",
            findings,
            recommendations_text,
            "pdf"
        )

        save_report(
            title,
            "InsightIQ AI",
            findings,
            recommendations_text,
            "pdf"
        )

        return send_file(
            io.BytesIO(content),
            mimetype=mimetype,
            as_attachment=True,
            download_name=filename
        )

    except Exception as exc:
        return render_template(
            "website.html",
            result=None,
            error=str(exc)
        )

@app.route("/comparison", methods=["GET", "POST"])
def website_comparison():
    result = None
    error = None

    if request.method == "POST":
        url1 = request.form.get("url1", "").strip()
        url2 = request.form.get("url2", "").strip()

        if not url1 or not url2:
            error = "Please enter both website URLs."

        elif url1 == url2:
            error = "Please enter two different websites."

        else:
            try:
                result = compare_websites(url1, url2)
            except Exception as exc:
                error = str(exc)

    return render_template(
        "comparison.html",
        result=result,
        error=error
    )


@app.route("/company", methods=["GET", "POST"])
def company_research():
    result = None
    error = None

    if request.method == "POST":
        company_name = request.form.get("company_name", "").strip()
        website = request.form.get("website", "").strip()

        if not website:
            error = "Please enter the company's official website."
        else:
            try:
                result = analyze_company(company_name, website)
            except Exception as exc:
                error = str(exc)

    return render_template(
        "company.html",
        result=result,
        error=error
    )


@app.route("/seo", methods=["GET", "POST"])
def seo_analyzer():
    result = None
    error = None

    if request.method == "POST":
        website = request.form.get("website", "").strip()

        if not website:
            error = "Please enter a website URL."
        else:
            try:
                result = analyze_seo(website)
            except Exception as exc:
                error = str(exc)

    return render_template(
        "seo.html",
        result=result,
        error=error
    )


@app.route("/competitors", methods=["GET", "POST"])
def competitor_monitoring():

    results = None
    error = None

    if request.method == "POST":

        websites_text = request.form.get("websites", "")

        websites = websites_text.splitlines()

        try:
            results = monitor_competitors(websites)

        except Exception as exc:
            error = str(exc)

    return render_template(
        "competitors.html",
        results=results,
        error=error
    )



@app.route("/research", methods=["GET", "POST"])
def ai_research():

    result = None
    error = None

    if request.method == "POST":

        query = request.form.get("query", "").strip()

        try:
            result = conduct_research(query)

        except requests.RequestException:
            error = "Search service is temporarily unavailable. Please try again."

        except Exception as exc:
            error = str(exc)

    return render_template(
        "research.html",
        result=result,
        error=error
    )

@app.route("/assistant", methods=["GET", "POST"])
def ai_assistant():

    response = None
    error = None
    user_message = ""

    if request.method == "POST":

        user_message = request.form.get("message", "").strip()
        uploaded_file = request.files.get("file")

        try:
            if uploaded_file and uploaded_file.filename:

                filename = uploaded_file.filename.lower()

                # CSV and Excel analysis
                if filename.endswith((".csv", ".xlsx", ".xls")):

                    df = load_dataset(uploaded_file)

                    (
                        statistics,
                        preview,
                        numeric,
                        outliers,
                        correlations,
                        insights
                    ) = analyze_dataframe(df)

                    response = (
                        "DATASET ANALYSIS RESULTS\n\n"
                        f"Rows: {statistics['rows']}\n"
                        f"Columns: {statistics['columns']}\n"
                        f"Missing values: {statistics['missing_total']}\n"
                        f"Duplicate rows: {statistics['duplicates']}\n\n"
                        "AUTOMATIC INSIGHTS\n"
                    )

                    if insights:
                        response += "\n".join(
                            str(item) for item in insights
                        )
                    else:
                        response += "No additional insights found."

                # PDF analysis
                elif filename.endswith(".pdf"):

                    pdf_result = analyze_pdf(uploaded_file)

                    pdf_text = pdf_result.get("text", "")

                    response = (
                        "PDF ANALYSIS RESULTS\n\n"
                        f"Pages: {pdf_result['pages_count']}\n"
                        f"Words: {pdf_result['words']}\n"
                        f"Characters: {pdf_result['characters']}\n\n"
                        "EXTRACTED TEXT:\n\n"
                    )

                    if pdf_text.strip():
                        response += pdf_text[:3000]
                    else:
                        response += (
                            "No extractable text found. "
                            "The PDF may contain scanned images."
                        )

                else:
                    raise ValueError(
                        "Unsupported file. Upload CSV, Excel, or PDF."
                    )

            elif user_message:
                response = generate_response(user_message)

            else:
                raise ValueError(
                    "Please enter a question or upload a file."
                )

        except ValueError as exc:
            error = str(exc)

        except Exception as exc:
            print("Assistant error:", exc)
            error = "Something went wrong. Please try again."

    return render_template(
        "assistant.html",
        response=response,
        error=error,
        user_message=user_message
    )
@app.route("/reports", methods=["GET", "POST"])
def reports_export():

    error = None

    if request.method == "POST":

        title = request.form.get("title", "")
        project = request.form.get("project", "")
        findings = request.form.get("findings", "")
        recommendations = request.form.get("recommendations", "")
        export_format = request.form.get("format", "pdf")

        try:
            content, mimetype, filename = generate_report(
                title,
                project,
                findings,
                recommendations,
                export_format
            )

            # Save report in database
            save_report(
                title,
                project,
                findings,
                recommendations,
                export_format
            )

            return send_file(
                io.BytesIO(content),
                mimetype=mimetype,
                as_attachment=True,
                download_name=filename
            )

        except ValueError as exc:
            error = str(exc)

        except Exception as exc:
            error = "Report generation failed: " + str(exc)

    return render_template(
        "reports.html",
        error=error,
        reports=get_report_history()
    )


@app.route("/reports/download/<int:report_id>")
def download_old_report(report_id):
    report = get_report_by_id(report_id)

    if not report:
        return "Report not found", 404

    content, mimetype, filename = generate_report(
        report["title"],
        report["project"],
        report["findings"],
        report["recommendations"],
        report["export_format"]
    )

    return send_file(
        io.BytesIO(content),
        mimetype=mimetype,
        as_attachment=True,
        download_name=filename
    )


if __name__ == "__main__":
    app.run(debug=True)
