import os
import json
import smtplib
import sys
from email.message import EmailMessage
from datetime import datetime, timezone

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

JSON_FILE = "semgrep-report.json"
PDF_FILE = "rapport-securite-semgrep.pdf"

CI_CD_PATH_MARKERS = (
    ".github/",
    ".gitlab-ci",
    "Jenkinsfile",
    "azure-pipelines",
    ".circleci/",
    "bitbucket-pipelines",
)
CI_CD_RULE_MARKERS = (
    "github-actions",
    "gitlab-ci",
    "circleci",
    "jenkins",
    "azure-pipelines",
    "ci-cd",
    "cicd",
)


def escape_html(text):
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def classify_finding(finding):
    """Classe une anomalie : CI/CD (pipeline) ou applicative (code métier)."""
    path = (finding.get("path") or "").replace("\\", "/").lower()
    rule = (finding.get("check_id") or "").lower()

    if any(marker in path for marker in CI_CD_PATH_MARKERS):
        return "cicd"
    if any(marker in rule for marker in CI_CD_RULE_MARKERS):
        return "cicd"
    return "app"


def format_finding(index, finding):
    extra = finding.get("extra", {})
    start = finding.get("start", {})
    category = classify_finding(finding)
    return {
        "index": index,
        "category": category,
        "category_label": (
            "CI/CD (pipeline)" if category == "cicd" else "Applicative"
        ),
        "severity": extra.get("severity", "Non précisée"),
        "message": extra.get("message", "Aucune description disponible"),
        "rule": finding.get("check_id", "Règle inconnue"),
        "file_path": finding.get("path", "Fichier inconnu"),
        "line": start.get("line", "Inconnue"),
        "references": extra.get("metadata", {}).get("references", []),
    }


def split_findings(findings):
    app_findings = [f for f in findings if f["category"] == "app"]
    cicd_findings = [f for f in findings if f["category"] == "cicd"]
    return app_findings, cicd_findings


def append_finding_lines(lines, item):
    lines.extend(
        [
            f"[{item['index']}] Sévérité : {item['severity']}",
            f"    Catégorie  : {item['category_label']}",
            f"    Règle      : {item['rule']}",
            f"    Fichier    : {item['file_path']}",
            f"    Ligne      : {item['line']}",
            f"    Description: {item['message']}",
        ]
    )
    if item["references"]:
        lines.append(
            "    Références : " + ", ".join(str(ref) for ref in item["references"])
        )
    lines.append("")


def build_email_body(findings, run_url):
    app_findings, cicd_findings = split_findings(findings)

    lines = [
        "Bonjour,",
        "",
        "Le déploiement / pipeline a été BLOQUÉ suite à l'analyse de sécurité Semgrep.",
        "Des anomalies ont été détectées. Elles doivent être corrigées",
        "avant qu'un nouveau déploiement puisse aboutir.",
        "",
        f"Projet : {os.getenv('GITHUB_REPOSITORY', 'Projet non identifié')}",
        f"Branche : {os.getenv('GITHUB_REF_NAME', 'inconnue')}",
        f"Commit : {os.getenv('GITHUB_SHA', 'inconnu')[:12]}",
        f"Date (UTC) : {datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M')}",
        f"Nombre total d'anomalies : {len(findings)}",
        f"  - Applicatives : {len(app_findings)}",
        f"  - CI/CD        : {len(cicd_findings)}",
        "",
        "Lien vers le run GitHub Actions :",
        run_url,
        "",
        "Le rapport PDF complet est joint à cet e-mail.",
        "Vous pouvez aussi le télécharger depuis l'onglet Artifacts du run ci-dessus.",
        "",
    ]

    lines.extend(
        [
            "=" * 60,
            f"A. ANOMALIES APPLICATIVES ({len(app_findings)})",
            "   Code métier / API / dépendances applicatives",
            "=" * 60,
            "",
        ]
    )
    if app_findings:
        for item in app_findings:
            append_finding_lines(lines, item)
    else:
        lines.append("Aucune anomalie applicative détectée.")
        lines.append("")

    lines.extend(
        [
            "=" * 60,
            f"B. ANOMALIES CI/CD ({len(cicd_findings)})",
            "   Workflows, pipelines, configuration d'intégration continue",
            "=" * 60,
            "",
        ]
    )
    if cicd_findings:
        for item in cicd_findings:
            append_finding_lines(lines, item)
    else:
        lines.append("Aucune anomalie CI/CD détectée.")
        lines.append("")

    lines.extend(
        [
            "=" * 60,
            "ACTIONS ATTENDUES",
            "=" * 60,
            "",
            "1. Corriger les anomalies applicatives dans le code source.",
            "2. Corriger les anomalies CI/CD dans les workflows / pipelines.",
            "3. Pousser un nouveau commit pour relancer le pipeline.",
            "4. Le déploiement ne reprendra que si Semgrep ne signale plus d'anomalie.",
            "",
            "Cordialement,",
            "Système automatisé de surveillance de sécurité",
        ]
    )
    return "\n".join(lines)


def append_finding_pdf(story, styles, item):
    story.extend(
        [
            Paragraph(
                f"{item['index']}. {escape_html(item['severity'])} - "
                f"{escape_html(item['rule'])}",
                styles["Heading3"],
            ),
            Paragraph(
                f"<b>Catégorie :</b> {escape_html(item['category_label'])}",
                styles["SmallText"],
            ),
            Paragraph(
                f"<b>Fichier :</b> {escape_html(item['file_path'])}",
                styles["SmallText"],
            ),
            Paragraph(
                f"<b>Ligne :</b> {escape_html(item['line'])}",
                styles["SmallText"],
            ),
            Paragraph(
                f"<b>Description :</b> {escape_html(item['message'])}",
                styles["SmallText"],
            ),
            Spacer(1, 8),
        ]
    )
    if item["references"]:
        refs = ", ".join(escape_html(ref) for ref in item["references"])
        story.append(Paragraph(f"<b>Références :</b> {refs}", styles["SmallText"]))
        story.append(Spacer(1, 8))


def generate_pdf(findings):
    app_findings, cicd_findings = split_findings(findings)

    doc = SimpleDocTemplate(
        PDF_FILE,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
    )

    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="SmallText",
            parent=styles["BodyText"],
            fontSize=9,
            leading=13,
        )
    )

    story = [
        Paragraph("RAPPORT D'ANALYSE DE SECURITE", styles["Title"]),
        Spacer(1, 12),
        Paragraph("Analyse automatisée réalisée avec Semgrep", styles["Heading2"]),
        Paragraph(
            f"Date : {datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M UTC')}",
            styles["BodyText"],
        ),
        Paragraph(
            f"Projet : {escape_html(os.getenv('GITHUB_REPOSITORY', 'Projet non identifié'))}",
            styles["BodyText"],
        ),
        Paragraph(
            "Statut : pipeline / déploiement BLOQUÉ suite aux anomalies ci-dessous."
            if findings
            else "Statut : aucune anomalie — pipeline non bloqué par Semgrep.",
            styles["BodyText"],
        ),
        Spacer(1, 15),
        Paragraph("1. Synthèse", styles["Heading2"]),
        Paragraph(
            f"Nombre total d'anomalies détectées : <b>{len(findings)}</b>",
            styles["BodyText"],
        ),
        Paragraph(
            f"• Anomalies <b>applicatives</b> : <b>{len(app_findings)}</b> "
            "(code métier, API, dépendances applicatives)",
            styles["BodyText"],
        ),
        Paragraph(
            f"• Anomalies <b>CI/CD</b> : <b>{len(cicd_findings)}</b> "
            "(workflows, pipelines, configuration d'intégration continue)",
            styles["BodyText"],
        ),
        Spacer(1, 15),
    ]

    # Section applicative
    story.append(
        Paragraph(
            f"2. Anomalies applicatives ({len(app_findings)})",
            styles["Heading2"],
        )
    )
    story.append(
        Paragraph(
            "Problèmes liés au code de l'application (API, logique métier, "
            "dépendances runtime).",
            styles["SmallText"],
        )
    )
    story.append(Spacer(1, 8))

    if app_findings:
        for item in app_findings:
            append_finding_pdf(story, styles, item)
    else:
        story.append(
            Paragraph("Aucune anomalie applicative détectée.", styles["BodyText"])
        )
        story.append(Spacer(1, 8))

    # Section CI/CD
    story.append(Spacer(1, 10))
    story.append(
        Paragraph(
            f"3. Anomalies CI/CD ({len(cicd_findings)})",
            styles["Heading2"],
        )
    )
    story.append(
        Paragraph(
            "Problèmes liés aux pipelines et à la configuration "
            "(GitHub Actions, workflows, outils d'intégration continue).",
            styles["SmallText"],
        )
    )
    story.append(Spacer(1, 8))

    if cicd_findings:
        for item in cicd_findings:
            append_finding_pdf(story, styles, item)
    else:
        story.append(
            Paragraph("Aucune anomalie CI/CD détectée.", styles["BodyText"])
        )
        story.append(Spacer(1, 8))

    story.extend(
        [
            Spacer(1, 12),
            Paragraph("4. Recommandations", styles["Heading2"]),
            Paragraph(
                "Traiter séparément les deux familles d'anomalies : "
                "les alertes <b>applicatives</b> concernent le code déployé ; "
                "les alertes <b>CI/CD</b> concernent la chaîne d'intégration "
                "(ex. pins SHA des actions GitHub). "
                "Vérifier chaque alerte Semgrep avant de conclure à une "
                "vulnérabilité confirmée. Tant que des anomalies restent "
                "ouvertes, le déploiement reste bloqué.",
                styles["BodyText"],
            ),
        ]
    )

    doc.build(story)


def send_email(findings, run_url):
    username = os.environ["MAIL_USERNAME"]
    password = os.environ["MAIL_APP_PASSWORD"]
    recipients = [
        address.strip()
        for address in os.environ["MAIL_TO"].split(",")
        if address.strip()
    ]

    if not recipients:
        raise ValueError("Aucun destinataire n'est configuré.")

    app_findings, cicd_findings = split_findings(findings)
    message = EmailMessage()
    message["Subject"] = (
        f"[SECURITE] Pipeline bloqué — {len(findings)} anomalie(s) "
        f"(app: {len(app_findings)}, CI/CD: {len(cicd_findings)}) — "
        + os.getenv("GITHUB_REPOSITORY", "Projet")
    )
    message["From"] = username
    message["To"] = ", ".join(recipients)
    message.set_content(build_email_body(findings, run_url))

    with open(PDF_FILE, "rb") as pdf:
        message.add_attachment(
            pdf.read(),
            maintype="application",
            subtype="pdf",
            filename=PDF_FILE,
        )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(username, password)
        server.send_message(message, to_addrs=recipients)


def main():
    with open(JSON_FILE, "r", encoding="utf-8") as file:
        report = json.load(file)

    results = report.get("results", [])
    findings = [format_finding(i, item) for i, item in enumerate(results, start=1)]

    run_url = (
        os.getenv("GITHUB_SERVER_URL", "https://github.com")
        + "/"
        + os.getenv("GITHUB_REPOSITORY", "")
        + "/actions/runs/"
        + os.getenv("GITHUB_RUN_ID", "")
    )

    # PDF toujours généré (même sans anomalie) pour l'artifact Actions.
    generate_pdf(findings)
    print(f"Rapport PDF généré : {PDF_FILE}")

    if not findings:
        print("Aucune anomalie détectée. Aucun e-mail envoyé.")
        return 0

    app_findings, cicd_findings = split_findings(findings)
    print(
        f"Répartition : {len(app_findings)} applicative(s), "
        f"{len(cicd_findings)} CI/CD."
    )

    send_email(findings, run_url)
    print("Rapport envoyé aux destinataires (corps détaillé + PDF).")

    # Le pipeline reste en échec si Semgrep a trouvé des anomalies.
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(f"Erreur lors de la génération ou de l'envoi : {error}")
        sys.exit(2)
