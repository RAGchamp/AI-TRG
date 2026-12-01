import re, sys
SRC = r"C:/Daya/RAGchamp/MLops/INFO/CHAMP-VS-CHALL-DATABRICKS.html"
OUT = r"C:/Daya/RAGchamp/AI-TRG/COURSE/CHAMP-VS-CHALL-DATABRICKS.html"
s = open(SRC, encoding="utf-8").read()

def R(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"expected 1 match, found {n}: {old[:90]!r}")
    s = s.replace(old, new)

CLASSES = ("Fraud &ndash; Card Not Present, Fraud &ndash; Lost/Stolen Card, Fraud &ndash; Counterfeit/Skimmed, "
           "Merchandise/Service Not Received, Not as Described/Defective, Duplicate Charge, Incorrect Amount, "
           "Credit Not Processed, Cancelled Recurring Charge, and Other")

# ---------------------------------------------------------------- head / hero
R("Automating a Scikit-learn Claim Root-Cause Classifier</title>",
  "Automating a Scikit-learn Credit-Card Dispute Reason Classifier</title>")
R(" &middot; 19 Sep 2026</span>", "</span>")
R("classifier that assigns a Homeowner's Insurance claim to one of <strong>10 root causes</strong> from its claim description text",
  "classifier that assigns a credit-card <strong>cardholder dispute</strong> to one of <strong>10 dispute reasons</strong> from the cardholder's description")

# ---------------------------------------------------------------- 0. picture
R("1. DELTA TABLE &mdash; claims_labeled (claim_description, root_cause)          ",
  "1. DELTA TABLE &mdash; disputes_labeled (dispute_description, dispute_reason)  ")
R("models:/insurance_prod.claims_ml.claim_root_cause_classifier@champion      ",
  "models:/cards_prod.disputes_ml.dispute_reason_classifier@champion          ")

# ---------------------------------------------------------------- 1. problem
R("""A Homeowner's Insurance carrier wants every incoming claim automatically routed to the correct handling queue the moment it's filed. The model reads the free-text <strong>claim description</strong> an adjuster or policyholder enters and predicts one of <strong>10 root-cause classes</strong> &mdash; e.g. Wind/Hail, Water Damage &ndash; Plumbing, Water Damage &ndash; Weather, Fire/Lightning, Theft/Vandalism, Liability, Roof Damage, Foundation/Structural, Mold, and Other.""",
  f"""A credit-card issuer wants every incoming cardholder dispute routed to the correct dispute or chargeback queue the moment it's filed, whether through the mobile app, online banking or a call-center agent. Fraud disputes need the card blocked and reissued straight away. Billing disputes need merchant evidence and the right card-network chargeback reason code. The model reads the free-text <strong>dispute description</strong> the cardholder or agent enters and predicts one of <strong>10 dispute-reason classes</strong> &mdash; {CLASSES}.""")
R("New labeled claims arrive continuously as adjusters close claims &mdash; the class distribution and vocabulary drift over time (new storm events, new phrasing, new fraud patterns), so the model that was best six months ago may not be best now.",
  "New labeled disputes arrive continuously as dispute analysts close cases &mdash; the class distribution and vocabulary drift over time (new merchant types, subscription and buy-now-pay-later billing, new phrasing, new fraud schemes), so the model that was best six months ago may not be best now.")
R("(e.g. Water Damage and Wind/Hail dominate; Mold and Foundation/Structural are rare)",
  "(e.g. Fraud &ndash; Card Not Present and Merchandise/Service Not Received dominate; Fraud &ndash; Counterfeit/Skimmed and Incorrect Amount are rare)")

# ---------------------------------------------------------------- 3. platform
R("Stores <code>claims_labeled</code> and the fixed", "Stores <code>disputes_labeled</code> and the fixed")
R("(<code>catalog.schema.claim_root_cause_classifier</code>)", "(<code>catalog.schema.dispute_reason_classifier</code>)")

# ---------------------------------------------------------------- 4. data prep
R("Read the labeled claims from a governed Delta table", "Read the labeled disputes from a governed Delta table")
R('''df = spark.table("insurance_prod.claims_ml.claims_labeled").toPandas()
# columns: claim_id, claim_description, root_cause''',
  '''df = spark.table("cards_prod.disputes_ml.disputes_labeled").toPandas()
# columns: dispute_id, dispute_description, dispute_reason   (card numbers already tokenized/redacted)''')
R('''    df["claim_description"], df["root_cause"],
    test_size=0.15, stratify=df["root_cause"], random_state=42,''',
  '''    df["dispute_description"], df["dispute_reason"],
    test_size=0.15, stratify=df["dispute_reason"], random_state=42,''')
R('''spark.createDataFrame(pd.DataFrame({"claim_description": X_train, "root_cause": y_train})) \\
     .write.mode("overwrite").saveAsTable("insurance_prod.claims_ml.claims_train")
# ... repeat for claims_val, claims_test''',
  '''spark.createDataFrame(pd.DataFrame({"dispute_description": X_train, "dispute_reason": y_train})) \\
     .write.mode("overwrite").saveAsTable("cards_prod.disputes_ml.disputes_train")
# ... repeat for disputes_val, disputes_test''')

# ---------------------------------------------------------------- 5. search space
R("# helps with the rare classes (Mold, Foundation)", "# helps with the rare classes (Counterfeit, Incorrect Amount)")
R("<p>Take one example claim description: <em>&ldquo;Heavy rain caused water to seep through the roof and damage the ceiling in the upstairs bedroom.&rdquo;</em> Here's what each knob changes about how the model reads it.</p>",
  "<p>Take one example dispute description: <em>&ldquo;I was charged twice for the same hotel stay &mdash; two identical $412 charges on the same day, and the hotel has not reversed one.&rdquo;</em> Here's what each knob changes about how the model reads it.</p>")
R("the top N most useful words/phrases across all training claims.", "the top N most useful words/phrases across all training disputes.")
R("rare-but-diagnostic words like &ldquo;seep&rdquo; or &ldquo;efflorescence&rdquo; get crowded out by generic words like &ldquo;damage&rdquo; &mdash; hurts rare classes.",
  "rare-but-diagnostic words like &ldquo;skimmer&rdquo; or &ldquo;cloned&rdquo; get crowded out by generic words like &ldquo;charge&rdquo; &mdash; hurts rare classes.")
R("<strong>(1,1):</strong> sees &ldquo;water&rdquo; and &ldquo;damage&rdquo; separately and must infer the connection.<br><strong>(1,2)/(1,3):</strong> sees &ldquo;water damage&rdquo; as one feature, directly distinguishing it from an unrelated phrase like &ldquo;water heater&rdquo; (Plumbing, not Weather).",
  "<strong>(1,1):</strong> sees &ldquo;not&rdquo; and &ldquo;received&rdquo; separately and must infer the connection.<br><strong>(1,2)/(1,3):</strong> sees &ldquo;not received&rdquo; as one feature, directly distinguishing it from a phrase like &ldquo;received damaged&rdquo; (Not as Described, not Merchandise Not Received), or &ldquo;charged twice&rdquo; from &ldquo;charged more&rdquo; (Duplicate Charge vs. Incorrect Amount).")
R("How many different claims a word/phrase must appear in before it's allowed as a feature at all.",
  "How many different disputes a word/phrase must appear in before it's allowed as a feature at all.")
R("keeps rare but meaningful terms (e.g. &ldquo;efflorescence&rdquo; seen in only 2 claims) &mdash; but also keeps noise.<br><strong>High (5):</strong> cleaner vocabulary, but discards rare words that may be exactly what distinguishes Mold or Foundation/Structural claims.",
  "keeps rare but meaningful terms (e.g. &ldquo;skimmer&rdquo; seen in only 2 disputes) &mdash; but also keeps noise.<br><strong>High (5):</strong> cleaner vocabulary, but discards rare words that may be exactly what distinguishes Counterfeit/Skimmed or Incorrect Amount disputes.")
R("may be too simple to separate closely related classes (e.g. Water Damage &ndash; Weather vs. Water Damage &ndash; Plumbing).",
  "may be too simple to separate closely related classes (e.g. Duplicate Charge vs. Incorrect Amount).")
R("<strong>underperform on rare classes</strong> (Mold, Foundation/Structural)", "<strong>underperform on rare classes</strong> (Counterfeit/Skimmed, Incorrect Amount)")

# ---------------------------------------------------------------- 5.4 overfitting example
R("but have no real relationship to the root cause.", "but have no real relationship to the dispute reason.")
R("""<p class="mb-2"><strong>Worked example:</strong> Suppose adjuster <em>R. Alvarez</em> handles most claims in one territory, and that territory happens to file mostly <strong>Water Damage &ndash; Plumbing</strong> claims. Purely by coincidence of who works which territory &mdash; not because her name has any real connection to plumbing &mdash; the token &ldquo;alvarez&rdquo; shows up disproportionately often in Plumbing claim descriptions in the training set (adjuster notes get appended to the free text).""",
  """<p class="mb-2"><strong>Worked example:</strong> Suppose dispute analyst <em>R. Alvarez</em> works most disputes from the travel and airline merchant portfolio, and that portfolio happens to file mostly <strong>Merchandise/Service Not Received</strong> disputes (cancelled flights, unused bookings). Purely by coincidence of who works which portfolio &mdash; not because the name has any real connection to non-delivery &mdash; the token &ldquo;alvarez&rdquo; shows up disproportionately often in Not Received dispute descriptions in the training set (analyst notes get appended to the free text).""")
R("""<p class="mb-0">Now a brand-new claim comes in, also handled by Alvarez, but it's actually storm damage: <em>&ldquo;Alvarez inspected roof damage from last week's hailstorm.&rdquo;</em> The model has learned &ldquo;alvarez&rdquo; &rarr; lean Plumbing, so it <strong>confidently misroutes</strong> a Wind/Hail claim to the Plumbing queue. Nothing about the actual claim content justified that prediction &mdash; the model latched onto a name that was never a genuine signal, and it will keep making this exact mistake on every future claim Alvarez touches, regardless of what actually happened.</p>""",
  """<p class="mb-0">Now a brand-new dispute comes in, also worked by Alvarez, but it's actually fraud: <em>&ldquo;Alvarez reviewed: cardholder says the card was in their wallet when an airline ticket was bought online from another country.&rdquo;</em> The model has learned &ldquo;alvarez&rdquo; &rarr; lean Not Received, so it <strong>confidently misroutes</strong> a Card-Not-Present fraud dispute to the merchant-dispute queue. The card isn't blocked, the fraudster keeps using it, and the case starts in the wrong process against the Regulation Z clock. Nothing about the actual dispute content justified that prediction &mdash; the model latched onto a name that was never a genuine signal, and it will keep making this exact mistake on every future dispute Alvarez touches, regardless of what actually happened.</p>""")
R("e.g. Water Damage &ndash; Weather vs. Water Damage &ndash; Plumbing &mdash; because tree splits",
  "e.g. Duplicate Charge vs. Incorrect Amount &mdash; because tree splits")
R("<strong>Compounds on rare classes:</strong> Mold and Foundation/Structural have the fewest training examples",
  "<strong>Compounds on rare classes:</strong> Counterfeit/Skimmed and Incorrect Amount have the fewest training examples")
R("it has essentially memorized the training claims (including", "it has essentially memorized the training disputes (including")
R("won't hold up on the genuinely new phrasing every future live claim will contain", "won't hold up on the genuinely new phrasing every future live dispute will contain")

# ---------------------------------------------------------------- 6. training loop
R('mlflow.set_experiment("/Shared/claims/root_cause_champion_challenger")',
  'mlflow.set_experiment("/Shared/disputes/dispute_reason_champion_challenger")')

# ---------------------------------------------------------------- 7. F1
R("""a model that always predicts "Water Damage &ndash; Weather" can look accurate while being useless for Mold or Foundation/Structural claims.""",
  """a model that always predicts "Fraud &ndash; Card Not Present" can look accurate while being useless for Counterfeit/Skimmed or Incorrect Amount disputes.""")
R("proportional to how often each root cause actually occurs, which matches the business goal of routing claims correctly on average.",
  "proportional to how often each dispute reason actually occurs, which matches the business goal of routing disputes correctly on average.")

# ---------------------------------------------------------------- 8. select best
R('MODEL_NAME = "insurance_prod.claims_ml.claim_root_cause_classifier"',
  'MODEL_NAME = "cards_prod.disputes_ml.dispute_reason_classifier"')

# ---------------------------------------------------------------- 10. workflow
R("""    claim_root_cause_champion_challenger:
      name: claim-root-cause-champion-challenger""",
  """    dispute_reason_champion_challenger:
      name: dispute-reason-champion-challenger""")
R("              experiment_path: /Shared/claims/root_cause_champion_challenger",
  "              experiment_path: /Shared/disputes/dispute_reason_champion_challenger")
R("              model_name: insurance_prod.claims_ml.claim_root_cause_classifier",
  "              model_name: cards_prod.disputes_ml.dispute_reason_classifier")
R('''            on_success: ["ml-team@insuranceco.com"]
            on_failure: ["ml-team@insuranceco.com"]''',
  '''            on_success: ["ml-team@example.com"]
            on_failure: ["ml-team@example.com"]''')
R("as soon as enough new labeled claims land in <code>claims_labeled</code>",
  "as soon as enough new labeled disputes land in <code>disputes_labeled</code>")

# ---------------------------------------------------------------- 11. guardrails
R("necessary but not sufficient to trust a model with claims routing. In a regulated insurance context especially,",
  "necessary but not sufficient to trust a model with dispute routing. In a regulated card-issuing context especially (Regulation Z billing-error timelines, card-network chargeback windows, model risk management review),")
R("on the rare classes (Mold, Foundation/Structural) didn't regress", "on the rare classes (Counterfeit/Skimmed, Incorrect Amount) didn't regress")
R("<strong>Human sign-off gate:</strong> for a claims-routing model,", "<strong>Human sign-off gate:</strong> for a dispute-routing model,")
R("should land in a Delta table for compliance review &mdash; not just live in MLflow tags.",
  "should land in a Delta table for compliance and model-risk review &mdash; not just live in MLflow tags.")

# ---------------------------------------------------------------- 12. monitoring
R("Log every production prediction (claim, predicted root cause, model version)", "Log every production prediction (dispute, predicted dispute reason, model version)")
R("input drift on <code>claim_description</code> over time.", "input drift on <code>dispute_description</code> over time.")
R("Once true labels catch up (an adjuster confirms the actual root cause)", "Once true labels catch up (a dispute analyst confirms the actual dispute reason when the case closes)")

# ---------------------------------------------------------------- 13. explainability
R("log the <strong>input</strong> (the claim description), the <strong>model's output</strong> (predicted root cause + confidence), and the <strong>top-k most similar training claims</strong> along with their true root causes &mdash; so an adjuster, auditor,",
  "log the <strong>input</strong> (the dispute description), the <strong>model's output</strong> (predicted dispute reason + confidence), and the <strong>top-k most similar training disputes</strong> along with their true dispute reasons &mdash; so a dispute analyst, auditor,")
R("Why this matters for a claims-routing model specifically", "Why this matters for a dispute-routing model specifically")
R("""an adjuster is far more likely to accept a routing decision if they can see "here are 5 past claims that read like this one""",
  """a dispute analyst is far more likely to accept a routing decision if they can see "here are 5 past disputes that read like this one""")
R("when a claim is misrouted, the logged neighbors show immediately", "when a dispute is misrouted, the logged neighbors show immediately")
R("(a hard, borderline claim)", "(a hard, borderline dispute)")
R("""insurance is a regulated domain; being able to reconstruct "why did the model say this, for this specific claim, on this date" from a log is often a compliance requirement, not just a nice-to-have.""",
  """card issuing is a regulated domain; being able to reconstruct "why did the model say this, for this specific dispute, on this date" from a log supports Regulation Z dispute handling, card-network audits and model risk management, and is often a compliance requirement, not just a nice-to-have.""")
R("turns any claim description into a numeric vector", "turns any dispute description into a numeric vector")
R("query the index for the closest training claims.", "query the index for the closest training disputes.")
R('''    "claim_description": X_train.values,
    "root_cause": y_train.values,''',
  '''    "dispute_description": X_train.values,
    "dispute_reason": y_train.values,''')
R('''def score_and_log(claim_id, claim_description):
    predicted_class = pipe.predict([claim_description])[0]
    predicted_conf = float(pipe.predict_proba([claim_description]).max())

    input_vec = pipe.named_steps["tfidf"].transform([claim_description])''',
  '''def score_and_log(dispute_id, dispute_description):
    predicted_class = pipe.predict([dispute_description])[0]
    predicted_conf = float(pipe.predict_proba([dispute_description]).max())

    input_vec = pipe.named_steps["tfidf"].transform([dispute_description])''')
R('''        "claim_id": claim_id,
        "claim_description": claim_description,
        "model_version": champion.version,
        "predicted_root_cause": predicted_class,
        "predicted_confidence": predicted_conf,
        "similar_training_claims": neighbors[
            ["train_row_id", "claim_description", "root_cause", "similarity"]''',
  '''        "dispute_id": dispute_id,
        "dispute_description": dispute_description,
        "model_version": champion.version,
        "predicted_dispute_reason": predicted_class,
        "predicted_confidence": predicted_conf,
        "similar_training_disputes": neighbors[
            ["train_row_id", "dispute_description", "dispute_reason", "similarity"]''')
R('.saveAsTable("insurance_prod.claims_ml.prediction_explainability_log")',
  '.saveAsTable("cards_prod.disputes_ml.prediction_explainability_log")')

R("""<p>For the live input <em>&ldquo;Heavy rain caused water to seep through the roof and damage the ceiling in the upstairs bedroom.&rdquo;</em>, the logged record renders as something like this:</p>""",
  """<p>For the live input <em>&ldquo;I was charged twice for the same hotel stay &mdash; two identical $412 charges on the same day, and the hotel has not reversed one.&rdquo;</em>, the logged record renders as something like this:</p>""")
R("""<thead><tr><th></th><th>Text</th><th>Root cause</th><th>Similarity</th></tr></thead>
            <tbody>
              <tr><td><strong>Live input</strong></td><td>&ldquo;Heavy rain caused water to seep through the roof&hellip;&rdquo;</td><td><strong>Model output: Water Damage &ndash; Weather</strong> (conf. 0.89)</td><td>&mdash;</td></tr>
              <tr><td>Neighbor 1</td><td>&ldquo;Storm caused rainwater to enter through the roofline into the attic&rdquo;</td><td>Water Damage &ndash; Weather</td><td>0.91</td></tr>
              <tr><td>Neighbor 2</td><td>&ldquo;Wind-driven rain seeped in around the roof flashing during the storm&rdquo;</td><td>Water Damage &ndash; Weather</td><td>0.88</td></tr>
              <tr><td>Neighbor 3</td><td>&ldquo;Water stain on ceiling after heavy rainstorm, roof inspected&rdquo;</td><td>Water Damage &ndash; Weather</td><td>0.85</td></tr>
              <tr><td>Neighbor 4</td><td>&ldquo;Basement pipe burst, water seeped into the drywall&rdquo;</td><td class="text-danger">Water Damage &ndash; Plumbing</td><td>0.79</td></tr>
              <tr><td>Neighbor 5</td><td>&ldquo;Roof shingles damaged, water intrusion during storm&rdquo;</td><td>Water Damage &ndash; Weather</td><td>0.77</td></tr>""",
  """<thead><tr><th></th><th>Text</th><th>Dispute reason</th><th>Similarity</th></tr></thead>
            <tbody>
              <tr><td><strong>Live input</strong></td><td>&ldquo;I was charged twice for the same hotel stay &mdash; two identical $412 charges&hellip;&rdquo;</td><td><strong>Model output: Duplicate Charge</strong> (conf. 0.89)</td><td>&mdash;</td></tr>
              <tr><td>Neighbor 1</td><td>&ldquo;Hotel billed me two times for one night, same amount, same date&rdquo;</td><td>Duplicate Charge</td><td>0.91</td></tr>
              <tr><td>Neighbor 2</td><td>&ldquo;Two identical charges from the same merchant on my statement&rdquo;</td><td>Duplicate Charge</td><td>0.88</td></tr>
              <tr><td>Neighbor 3</td><td>&ldquo;Charged twice for one booking, merchant said it would reverse but never did&rdquo;</td><td>Duplicate Charge</td><td>0.85</td></tr>
              <tr><td>Neighbor 4</td><td>&ldquo;Hotel charged $412 but my confirmed rate was $312&rdquo;</td><td class="text-danger">Incorrect Amount</td><td>0.79</td></tr>
              <tr><td>Neighbor 5</td><td>&ldquo;Same restaurant charge posted twice on my card&rdquo;</td><td>Duplicate Charge</td><td>0.77</td></tr>""")
R("the one disagreeing neighbor (Plumbing, at a noticeably lower similarity)", "the one disagreeing neighbor (Incorrect Amount, at a noticeably lower similarity)")
R("route that specific claim to a human reviewer", "route that specific dispute to a human reviewer")
R("(tens of thousands of claims)", "(tens of thousands of disputes)")
R("grows with every scored claim and embeds 5 neighbor records per row", "grows with every scored dispute and embeds 5 neighbor records per row")
R("two claims can be worded very differently", "two disputes can be worded very differently")
R("would find conceptually similar claims TF-IDF misses.", "would find conceptually similar disputes TF-IDF misses.")

# ---------------------------------------------------------------- 14. drift
R("<strong>the world the model sees in production no longer matching the world it was trained on</strong>. It's not a single failure mode &mdash; it's several distinct ways the training snapshot can go stale, each with a different root cause and a different detection signal.",
  "<strong>the world the model sees in production no longer matching the world it was trained on</strong>. It's not a single failure mode &mdash; it's several distinct ways the training snapshot can go stale, each with a different cause and a different detection signal.")
R("The four flavors of drift, with claims-classifier examples", "The four flavors of drift, with dispute-classifier examples")
R("but the true relationship between wording and root cause hasn't changed.", "but the true relationship between wording and dispute reason hasn't changed.")
R("""A new online chatbot intake channel replaces long adjuster narratives with short template phrases ("Water leak. Ceiling wet. Need inspection.") &mdash; very different vocabulary and sentence length from the training data.""",
  """A new in-app chatbot dispute flow replaces long call-center narratives with short template phrases ("Item not received. Want refund.") &mdash; very different vocabulary and sentence length from the training data.""")
R("<td>Live claims increasingly contain words", "<td>Live disputes increasingly contain words")
R("""Underwriting redefines how "gradual seepage over time" claims are routed &mdash; previously labeled Water Damage &ndash; Weather, now handled as a separate Maintenance/Neglect determination.""",
  """Dispute operations, following a card-network rule change, redefines how "free trial converted to a paid subscription" disputes are routed &mdash; previously labeled Cancelled Recurring Charge, now handled as Not as Described.""")
R("The overall <em>frequency</em> of each root cause shifts", "The overall <em>frequency</em> of each dispute reason shifts")
R("A record hurricane season pushes Wind/Hail and Water Damage &ndash; Weather from a combined 15% of claims to 45%.",
  "A major airline and two large online retailers fail in the same quarter, and the post-holiday returns season peaks at the same time. Merchandise/Service Not Received jumps from 12% of disputes to 40%.")
R("A vendor change to the claims intake system starts truncating <code>claim_description</code> at 200 characters",
  "A vendor change to the dispute intake system starts truncating <code>dispute_description</code> at 200 characters")

# 14.2 — full rewrite (insurance CAT planning → card-issuer peak-season / merchant-failure planning)
i = s.index('<div class="step-bar">14.2 ')
j = s.index('<div class="step-box">', i)
s = s[:i] + '''<div class="step-bar">14.2 <span class="step-title">&mdash; If the business already plans for peak dispute seasons, is label drift still an issue?</span></div>
      <div class="step-body">
        <p><strong>Short answer: it becomes a smaller problem, but not a solved one &mdash; it shifts from "will this hurt us" to "does reality match what we assumed."</strong> Most card issuers already plan for dispute peaks. Chargeback and fraud-loss reserves are budgeted for the post-holiday surge in January and February. Dispute-operations staffing is forecast by month. Card-network chargeback time limits are known in advance. Large merchant-failure events (an airline or retailer collapse) have a pre-agreed response playbook: bulk case creation, merchant-acquirer coordination and cardholder communications. If a Not-Received-heavy quarter was explicitly anticipated at that level, several of the original risks in this section are already priced in, not a surprise.</p>

        <div class="table-responsive">
          <table class="table table-bordered table-striped lib-table mb-3">
            <thead><tr><th></th><th>What good peak-season planning already covers</th><th>What it typically still doesn't cover</th></tr></thead>
            <tbody>
              <tr>
                <td><strong>Timing &amp; granularity</strong></td>
                <td>The seasonal forecast says a surge is <em>expected</em> and roughly how large, in aggregate, across the whole card portfolio.</td>
                <td>It doesn't say <em>which week</em> a merchant-failure spike starts, <em>which card product</em> or dispute-reason split it lands in, or how fast it ramps &mdash; the operational detail staffing and merchant-acquirer outreach actually need.</td>
              </tr>
              <tr>
                <td><strong>Reserves &amp; budgets</strong></td>
                <td>Aggregate chargeback and fraud-loss dollars for a "heavy season" scenario are reserved in advance.</td>
                <td>The reserve covers the <em>dollars</em>; it doesn't automatically retune dispute-level automation, analyst headcount, or provisional-credit and fraud-review rules the day the disputes actually arrive.</td>
              </tr>
              <tr>
                <td><strong>Composition assumption</strong></td>
                <td>The forecast assumes a typical profile for "a heavy season" (e.g. returns-driven, a certain Not-Received-to-Not-as-Described ratio).</td>
                <td>If <em>this</em> season's mix deviates from that profile &mdash; e.g. a fraud-driven spike from a large data breach instead of a returns-driven one &mdash; that's a fresh surprise even to an issuer that "planned for peaks."</td>
              </tr>
              <tr>
                <td><strong>Reversion assumption</strong></td>
                <td>"Peak season" implicitly assumes the spike is temporary and the mix reverts afterward.</td>
                <td>If it doesn't revert &mdash; e.g. a structural, year-over-year rise in subscription and Cancelled Recurring Charge disputes &mdash; treating every year as "just a peak" delays recognizing a permanent shift that should change long-run staffing and merchant policy, not just this season's response.</td>
              </tr>
            </tbody>
          </table>
        </div>

        <p>This reframes label-drift monitoring's job. In an issuer with no peak planning at all, the predicted-class-distribution shift <em>is</em> the bad news. In an issuer that already plans for peaks, the same signal becomes something more useful: a <strong>real-time, granular trigger and validation check</strong> for a plan that already exists on paper.</p>
        <ul class="checklist mb-3">
          <li><strong>Faster, more precise playbook activation:</strong> dispute operations doesn't have to wait for a public merchant-bankruptcy announcement or a manual volume count &mdash; a sharp, sustained move in the predicted-class distribution for one merchant category is an earlier, more granular trigger to activate surge staffing and merchant-acquirer outreach.</li>
          <li><strong>Validating the assumption, not just detecting a change:</strong> the useful question becomes "does this spike's size, speed, and dispute-reason composition match what our forecast assumed," not just "did the mix change." A spike that's larger, faster, or differently composed than the forecast is the genuinely new information &mdash; and the thing worth escalating.</li>
          <li><strong>Distinguishing this season's bump from a permanent trend:</strong> tracking the predicted-class distribution over <em>multiple</em> years (not just within one season) is what separates "a known, bounded, reverting peak" from "the baseline is actually moving" &mdash; a distinction the annual reserve budget alone won't make for you, because both look identical in year one.</li>
          <li><strong>The parts peak planning genuinely doesn't reach:</strong> dispute-level automation thresholds (e.g. automatic provisional credit below a dollar limit) and fraud-review sampling rates are usually tuned to normal-season base rates and rarely have a "surge mode" that retunes them automatically &mdash; these remain a real residual risk during a spike, even at a well-prepared issuer, and are worth an explicit surge-mode override.</li>
          <li><strong>Retraining still isn't the fix:</strong> the wording-to-label relationship hasn't changed, so a new champion model won't change much here either way &mdash; anticipated or not, this is an operations/finance response, which is why the predicted-class distribution deserves monitoring and alerting in its own right (Section 12), separate from accuracy/F1, regardless of how well the business thinks it has this covered.</li>
        </ul>
      </div>
    </div>

    ''' + s[j:]

R("<strong>The external world changes:</strong> weather patterns, catastrophe frequency, material costs, and fraud schemes evolve independently of the model",
  "<strong>The external world changes:</strong> fraud schemes, merchant behavior, payment methods (mobile wallets, buy-now-pay-later, subscriptions) and consumer shopping habits evolve independently of the model")
R("<strong>The business changes the rules underneath the model:</strong> new underwriting definitions, new claim-handling policies, or a new root-cause taxonomy change what",
  "<strong>The business changes the rules underneath the model:</strong> new card-network dispute rules, new dispute-handling policies, or a new dispute-reason taxonomy change what")
R("<strong>The customer/claim population shifts:</strong> expansion into a new state, a new product line, or a new demographic brings claim phrasing and root-cause mixes the training data never represented.",
  "<strong>The cardholder population shifts:</strong> a new co-branded travel card, a small-business card launch, or a new market brings dispute phrasing and dispute-reason mixes the training data never represented.")
R("with zero connection to the real-world claims themselves", "with zero connection to the real-world disputes themselves")
R("""<p>After an unusually active hail season, live Wind/Hail claims start mentioning drone roof inspections and newer synthetic roofing materials &mdash; vocabulary that barely existed when the champion was trained.""",
  """<p>After the issuer launches mobile-wallet provisioning, live fraud disputes start mentioning &ldquo;wallet added&rdquo;, &ldquo;one-time passcode&rdquo; and &ldquo;token&rdquo; &mdash; vocabulary that barely existed when the champion was trained.""")
R("""The practical effect: genuinely valid Wind/Hail claims start drifting toward <strong>"Other"</strong> or getting confused with Roof Damage, not because the model's logic is wrong, but because its vocabulary is frozen at training time while real-world claim language keeps moving.""",
  """The practical effect: genuine Card-Not-Present fraud disputes start drifting toward <strong>"Other"</strong> or getting confused with Lost/Stolen Card, not because the model's logic is wrong, but because its vocabulary is frozen at training time while real-world dispute language keeps moving.""")

R("&mdash; The root causes behind all four</span>", "&mdash; What causes all four</span>")

# ---------------------------------------------------------------- footer
R("automating champion/challenger evaluation for a scikit-learn claim root-cause classifier on Databricks and MLflow. Cluster sizes, cron schedules, and promotion margins are illustrative &mdash; tune them to your data volume, SLAs, and risk tolerance. 19 Sep 2026.",
  "automating champion/challenger evaluation for a scikit-learn credit-card dispute reason classifier on Databricks and MLflow. Cluster sizes, cron schedules, and promotion margins are illustrative &mdash; tune them to your data volume, SLAs, and risk tolerance.")

open(OUT, "w", encoding="utf-8").write(s)
left = sorted(set(m.group(0) for m in re.finditer(r"(?i)[^\s>]{0,30}(insur|claim|adjuster|policyholder|underwrit|hail|plumbing|mold|reinsur|homeowner|root.cause|CAT\b|carrier)[^\s<]{0,30}", s)))
print("leftovers:", left)
