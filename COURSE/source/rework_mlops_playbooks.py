"""Create financial-services course versions of the MLOps playbooks in C:\\Daya\\RAGchamp\\MLops\\INFO.
Originals are never modified; outputs go to C:\\Daya\\RAGchamp\\AI-TRG\\COURSE.
(CHAMP-VS-CHALL-DATABRICKS.html has its own script: rework_champ_challenger.py)"""
import re, sys

SRC_DIR = r"C:/Daya/RAGchamp/MLops/INFO/"
OUT_DIR = r"C:/Daya/RAGchamp/AI-TRG/COURSE/"

DATE_BADGE = re.compile(r"\s*(?:·|&middot;)\s*\d{2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) 20\d{2}")
DATE_ANY = re.compile(r"\s*\d{2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) 20\d{2}\.?")

def convert(name, pairs=(), words=()):
    s = open(SRC_DIR + name, encoding="utf-8").read()
    for old, new in pairs:                       # exact, must match once
        n = s.count(old)
        if n != 1:
            sys.exit(f"{name}: expected 1 match, found {n}: {old[:80]!r}")
        s = s.replace(old, new)
    for pat, new in words:                       # identifier renames, word-boundary, any count
        s, n = re.subn(pat, new, s)
        if n == 0:
            sys.exit(f"{name}: pattern not found: {pat}")
    s = DATE_BADGE.sub("", s)
    s = DATE_ANY.sub("", s)
    leftovers = sorted(set(re.findall(r"(?i)\b(insur\w*|telecom|claims?|adjuster|spam|imdb|fiber|month-to-month)\b", s)))
    open(OUT_DIR + name, "w", encoding="utf-8").write(s)
    print(f"{name}: written; non-FS leftovers: {leftovers or 'none'}")

# ------------------------------------------------------------------ AutoML (already FS: retirement planning)
convert("AUTOML-BASICS.html")

# ------------------------------------------------------------------ DS vs MLOps roles
convert("MLOPS-VS-DATASCIENTIST.html", pairs=[
    ('a vague business ask ("reduce churn")', 'a vague business ask ("reduce credit-card attrition")'),
    ("an alert fires that a fraud-detection model's precision has dropped.",
     "an alert fires that a credit-card fraud-detection model's precision has dropped."),
])

# ------------------------------------------------------------------ ML methods cheat sheet
convert("ML-METHODS.html", pairs=[
    ("loved by regulators (credit, insurance).", "loved by regulators (credit scoring, lending decisions)."),
    ('how often the word <em>"free"</em> appears in spam vs. non-spam,',
     'how often the phrase <em>"verify your account"</em> appears in phishing vs. genuine bank emails,'),
    ('''spam_clf = make_pipeline(
    TfidfVectorizer(ngram_range=(1, 2), min_df=2, stop_words="english"),
    MultinomialNB(alpha=0.1),
)
spam_clf.fit(train_texts, train_labels)
spam_clf.predict(["Congratulations, you won a FREE cruise!"])''',
     '''phishing_clf = make_pipeline(
    TfidfVectorizer(ngram_range=(1, 2), min_df=2, stop_words="english"),
    MultinomialNB(alpha=0.1),
)
phishing_clf.fit(train_texts, train_labels)      # emails sent to customers: 1 = phishing, 0 = genuine
phishing_clf.predict(["Your card has been locked. Verify your account now to avoid closure."])'''),
    ("the classic tool for <strong>customer segmentation</strong>.",
     "the classic tool for <strong>customer segmentation</strong> (e.g. grouping cardholders by spend, balance and payment behavior)."),
    ("new_seg  = km.predict(new_Xs)         # assign new customers",
     "new_seg  = km.predict(new_Xs)         # assign new cardholders to a segment"),
    ('clf("The deployment went smoothly and latency dropped by half.")',
     'clf("The bank waived my late fee and fixed the billing error the same day.")'),
    ('vectors = encoder.encode(["reset my password", "how do I change login?"])',
     'vectors = encoder.encode(["dispute a card charge", "how do I report a transaction I don\'t recognize?"])'),
    ('ds = load_dataset("imdb")',
     '# credit-card complaint narratives: text, label (1 = fraud-related, 0 = other)\n'
     'ds = load_dataset("csv", data_files={"train": "complaints_train.csv", "test": "complaints_test.csv"})'),
    ('trainer.save_model("sentiment-model")', 'trainer.save_model("complaint-model")'),
])

# ------------------------------------------------------------------ Model file formats cheat sheet
convert("ML-MODEL-FILES-GUIDE.html", pairs=[
    ("(banking, insurance, SAS/R shops)", "(banking, lending, card issuing, SAS/R shops)"),
], words=[
    (r"\bchurn-classifier\b", "credit-default-classifier"),
])

# ------------------------------------------------------------------ Productionize sklearn model in Databricks
#   telecom churn  ->  credit-card churn (attrition). 'churn' identifiers stay: card churn is standard banking usage.
convert("HOW-TO-PRODUCTIONIZE-ML-MODEL-IN-DATABRICKS.html", pairs=[
    ("A data scientist has a <strong>scikit-learn churn classifier</strong>",
     "A data scientist at a card issuer has a <strong>scikit-learn credit-card churn (attrition) classifier</strong>"),
    ("<p>Predict whether a telecom customer will churn in the next 30 days. Input is one row per customer:</p>",
     "<p>Predict whether a credit-card customer will churn &mdash; close the card or stop using it &mdash; in the next 30 days, so the retention team can make an offer first (an annual-fee waiver, a rewards bonus or a product change). Input is one row per card account:</p>"),
    ("<td>14</td><td>Numeric</td>", "<td>14</td><td>Numeric &mdash; months since the card was opened</td>"),
    ("<td>79.85</td><td>Numeric</td>", "<td>1240.50</td><td>Numeric &mdash; average monthly card spend</td>"),
    ("<td>1117.90</td><td>Numeric, may be null for new customers</td>",
     "<td>14210.75</td><td>Numeric, may be null for cards open less than 12 months</td>"),
    ("<td>3</td><td>Numeric</td>", "<td>3</td><td>Numeric &mdash; calls to card servicing</td>"),
    ("<td>month-to-month</td><td>Categorical (3 levels; unseen levels must not crash)</td>",
     "<td>classic</td><td>Categorical (3 levels: classic, gold, platinum; unseen levels must not crash)</td>"),
    ("<td>credit_card</td><td>Categorical</td>", "<td>min_payment</td><td>Categorical (autopay_full, manual_full, min_payment)</td>"),
    ("<td>fiber</td><td>Categorical</td>", "<td>travel</td><td>Categorical (cashback, travel, none)</td>"),
    ('"monthly_charges": 79.85,', '"monthly_spend": 1240.50,'),
    ('"total_charges": 1117.90,', '"spend_12m": 14210.75,'),
    ('"contract_type": "month-to-month", "payment_method": "credit_card",',
     '"card_product": "classic", "payment_behavior": "min_payment",'),
    ('"internet_service": "fiber"', '"rewards_program": "travel"'),
    ('contract_type: Literal["month-to-month", "one-year", "two-year"]',
     'card_product: Literal["classic", "gold", "platinum"]'),
], words=[
    (r"\bmonthly_charges\b", "monthly_spend"),
    (r"\btotal_charges\b", "spend_12m"),
    (r"\bcontract_type\b", "card_product"),
    (r"\bpayment_method\b", "payment_behavior"),
    (r"\binternet_service\b", "rewards_program"),
])

# ------------------------------------------------------------------ Productionize RAG/LLM app on AKS
convert("HOW-TO-PRODUCTIONIZE-RAG-APP-IN-AZURE-AKS.html", pairs=[
    ("A developer has a FastAPI app that works locally: it takes user input, calls a third-party data API, builds a prompt, calls a frontier model like OpenAI, formats the reply, and returns it.",
     "A wealth-management firm's developer has a FastAPI app that works locally: a <strong>retirement-planning assistant for financial advisors</strong>. It takes the advisor's question about a client, calls a third-party market-data API (fund prices, holdings, fees), builds a prompt, calls a frontier model like OpenAI, formats the reply, and returns it."),
])
