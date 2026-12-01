import json, html, sys, re
from collections import defaultdict

BOOKS_JSON = r"C:/Daya/RAGchamp/AI-TRG/AI-BOOKS/source/books.json"
OUT = r"C:/Daya/RAGchamp/AI-TRG/COURSE/course.html"
BOOK_LINK = "../AI-BOOKS/AI-BOOKS.html#book-{n}"

books = list(json.load(open(BOOKS_JSON, encoding="utf-8")).values())

CODE = {"RB":1,"AIE":2,"GDP":3,"DMLS":4,"BP":5,"GB":6,"MAS":7,"AAE":8,"CC":9,"ARAG":10,
        "CREW":11,"BAA":12,"AAS":13,"HOML":14,"LC":15,"HLLM":16,"HGAI":17,"ARM":18,"MCP":19,"CCM":20,"EVAL":21}

# Fix-ups for chapters with missing titles in the extracted TOC
TITLE_FIX = {(8, "20"): "AgentOps Engineering"}
GB_PARTS = {"a": "The Beginner Generative AI Handbook", "b": "The Ultimate Generative AI Guide",
            "c": "AI Deep Learning and Neural Networks"}

def clean(s):
    return s.replace("\ufffd", "—").strip()

def resolve(bn, tok):
    b = books[bn-1]; chs = b["chapters"]
    if tok == "i":
        for c in chs:
            if c["title"].lower().startswith("introduction"):
                return c, "Intro"
    if bn == 6:
        part = GB_PARTS[tok[0]]; num = tok[1:]
        for c in chs:
            if c["part"].startswith(part[:25]) and c["number"] == num:
                return c, f"{part.split(' ')[-1] if False else ''}Ch {num}"
    for c in chs:
        if c["number"] == tok:
            return c, ("App " + tok) if tok.isalpha() else ("Ch " + tok)
    raise KeyError(f"book {bn} chapter {tok} not found")

# ---- General (non-book) sources: MLOps playbooks in C:\Daya\RAGchamp\MLops\INFO
GEN_LINK = "../../MLops/INFO/{f}"
GEN_DOCS = {
 "ROLES": ("../ARTICLES/ARTICLE-7-MLOPS-VS-DATASCIENTIST.html", "Data Scientist vs. MLOps Engineer", {
   1:"Two Roles, One Lifecycle", 2:"The Data Scientist — Role & Responsibilities", 3:"The MLOps Engineer — Role & Responsibilities",
   4:"Side-by-Side Comparison", 5:"Phase 1 — Build", 6:"Phase 2 — Operationalize", 7:"Phase 3 — Maintain", 8:"Phase 4 — Monitor",
   9:"Automation, Testing & the Champion/Challenger Loop", 10:"Shared Tooling & Handoff Artifacts", 11:"Platform Deep Dive — Databricks & Snowflake",
   12:"Where Responsibilities Overlap", 13:"Common Anti-Patterns & Friction Points", 14:"RACI Matrix Across the Lifecycle",
   15:"A Day in the Life — Example Incident", 16:"Checklist for a Healthy DS/MLOps Handoff"}),
 "METHODS": ("../ARTICLES/ARTICLE-5-ML-METHODS.html", "Cheat Sheet: Leading Machine Learning Methods", {
   1:"The Libraries — Three Ways to Train a Model", 2:"Linear / Logistic Regression", 3:"Decision Tree (CART)", 4:"Random Forest",
   5:"XGBoost", 6:"LightGBM / CatBoost", 7:"SVM", 8:"k-Nearest Neighbors", 9:"Naive Bayes", 10:"K-Means / DBSCAN", 11:"PCA",
   12:"MLP", 13:"CNN", 14:"RNN / LSTM / GRU", 15:"Transformers", 16:"Evaluation & Hyperparameter Tuning", 17:"Library Support Matrix",
   18:"Decision Guide — Which Method to Pick"}),
 "FILES": ("../ARTICLES/ARTICLE-6-ML-MODEL-FILES-GUIDE.html", "Cheat Sheet: ML Model File Formats", {
   0:"The Lifecycle in One Picture", 1:".pkl / .pickle", 2:".joblib", 3:"SavedModel / .pb", 4:".h5 / .hdf5", 5:".pt / .pth", 6:"TorchScript",
   7:".safetensors", 8:".onnx", 9:".gguf", 10:"Native Tree-Ensemble Formats", 11:".pmml", 12:"MLmodel (MLflow)", 13:".tflite & .mlmodel",
   14:"Side-by-Side Comparison", 15:"Security — The Pickle Problem", 16:"Decision Guide — Which Format to Pick"}),
 "AUTOML": ("../ARTICLES/ARTICLE-1-AUTOML-BASICS.html", "AutoML Basics — Retirement-Planning Recommender", {
   0:"AutoML in One Picture", 1:"The Business Problem & the Model", 2:"What Is AutoML — Core Concepts", 3:"Why Data Scientists Reach for AutoML",
   4:"A Hand-Built scikit-learn Baseline", 5:"What AutoML Actually Searches", 6:"Running AutoML on the Same Data", 7:"Reading the Leaderboard",
   8:"Baseline vs. AutoML, Head to Head", 9:"Explainability", 10:"Guardrails — Regulated Financial Advice", 11:"Where the Data Scientist Still Adds Value",
   12:"Productionizing the Winner", 13:"AutoML vs. MLflow", 14:"AutoML Tool Landscape", 15:"Manual vs. AutoML — Quick Reference", 16:"End-to-End Checklist"}),
 "CHAMP": ("../ARTICLES/ARTICLE-2-CHAMP-VS-CHALL-DATABRICKS.html", "Champion vs. Challenger on Databricks & MLflow — Credit-Card Dispute Classifier", {
   0:"The Loop in One Picture", 1:"The Business Problem & the Model", 2:"Champion vs. Challenger — Core Concepts", 3:"Why Databricks + MLflow",
   4:"Data Prep & Splits", 5:"Define 10 Challenger Configurations", 6:"Training Loop: 10 MLflow Runs", 7:"Evaluate by F1 Score",
   8:"Pick the Best & Compare to Champion", 9:"Register & Promote via Aliases", 10:"Automating It — the Databricks Workflow",
   11:"Guardrails — Don't Auto-Promote Blindly", 12:"Monitoring & Re-triggering the Cycle",
   13:"Explainability at Inference — Logging Inputs, Outputs & Similar Records", 14:"Why Drift Happens", 15:"Quick Reference", 16:"End-to-End Checklist"}),
 "PRODML": ("../ARTICLES/ARTICLE-3-HOW-TO-PRODUCTIONIZE-ML-MODEL-IN-DATABRICKS.html", "How to Productionize a Credit-Card Churn Model in Databricks", {
   0:"The Two Paths in One Picture", 1:"Make the Model Production-Shaped", 2:"Track & Register with MLflow + Unity Catalog",
   3:"Repository Layout & Databricks Asset Bundles", 4:"Path A — Batch Scoring Job", 5:"Path B — Real-Time Model Serving Endpoint",
   6:"FastAPI on AKS Calling Databricks", 7:"Environment Variables — The Intricacies", 8:"\"I Want To…\" — Change Scenarios Playbook",
   9:"CI/CD & Model Promotion", 10:"Monitoring & Operations", 11:"Go-Live Checklist"}),
 "PRODRAG": ("../ARTICLES/ARTICLE-4-HOW-TO-PRODUCTIONIZE-RAG-APP-IN-AZURE-AKS.html", "How to Productionize a Retirement-Planning RAG / LLM App on Azure AKS", {
   0:"The App in One Picture", 1:"Capacity Planning — Do the Math First", 2:"Make the Code Production-Ready", 3:"Containerize",
   4:"Provision Azure Infrastructure (IaC)", 5:"Kubernetes Workload Manifests", 6:"Scaling & Performance for 1,000 Concurrent Users",
   7:"Observability", 8:"CI/CD", 9:"GitHub Best Practices & the Jenkins Promotion Pipeline", 10:"Security", 11:"Reliability, HA, and DR",
   12:"Cost Management", 13:"Environments", 14:"Go-Live Checklist", 15:"Rollout Sequence"}),
}

def parse_refs(spec):
    out = []
    for part in spec.split(";"):
        part = part.strip()
        if not part: continue
        code, chs = (part.split(":") + [""])[:2]
        code = code.strip()
        if code.startswith("GENERAL"):
            out.append((code, [])); continue
        if code.startswith("GEN-"):
            doc = GEN_DOCS[code[4:]]
            out.append((code, [(f"§{int(t)}", doc[2][int(t)]) for t in chs.split(",")]))
            continue
        bn = CODE[code]
        items = []
        for t in chs.split(","):
            t = t.strip()
            c, label = resolve(bn, t)
            title = TITLE_FIX.get((bn, c["number"]), c["title"])
            if bn == 6:
                label = f"{GB_PARTS[t[0]]} · Ch {t[1:]}"
            items.append((label, clean(title)))
        out.append((bn, items))
    return out

# ---------------------------------------------------------------- COURSE DATA
# Each module: id, title, level, hours, accent, goal, lab, topics
# Each topic: (title, summary, [learning points], refs)
MODULES = [
dict(id="m1", title="Foundations of AI & Machine Learning", level="Beginner", hours=10,
 goal="Build a shared vocabulary for AI, machine learning, deep learning and generative AI, and get hands-on with the classical ML toolkit that every later module assumes.",
 lab="Run an end-to-end credit-card default (or auto-loan delinquency) prediction project in scikit-learn: frame the problem, explore data, build a preprocessing pipeline, compare 3 models with cross-validation, and report the test score.",
 topics=[
  ("The AI Landscape & the Rise of AI Engineering",
   "Where AI, ML, deep learning, generative AI and foundation models fit, and how the AI-engineer role differs from data scientist and ML engineer.",
   ["AI vs ML vs DL vs GenAI — definitions and history", "Foundation models and why they changed how apps are built", "AI engineering vs traditional software / ML roles", "The AI engineering stack: application, model, infrastructure layers"],
   "RB:1; AIE:1; GB:a1,b1; HLLM:1"),
  ("Types of Machine Learning",
   "Supervised, unsupervised, semi-supervised, self-supervised and reinforcement learning; batch vs online; instance- vs model-based learning.",
   ["Learning paradigms and when each applies", "Main challenges: bad data, overfitting, underfitting", "Testing, validation and the no-free-lunch theorem"],
   "HOML:1; GB:c1"),
  ("End-to-End Machine Learning Project",
   "The full lifecycle of a real ML project, from framing the business objective to launching and monitoring the model.",
   ["Framing the problem and choosing a performance measure", "Data exploration, cleaning and preprocessing pipelines", "Model selection, fine-tuning with grid/random search", "The ML project checklist"],
   "HOML:2,A; DMLS:2"),
  ("Classification & Training Models",
   "Core supervised-learning mechanics: classifiers, error metrics, linear/polynomial regression, gradient descent and regularization.",
   ["Precision, recall, F1, ROC/AUC, confusion matrix", "Multiclass, multilabel and multioutput classification", "Gradient descent variants, learning curves", "Ridge, Lasso, Elastic Net, logistic & softmax regression"],
   "HOML:3,4"),
  ("Classic Algorithms: SVMs, Trees & Ensembles",
   "The workhorse algorithms for tabular data and how ensembles combine weak learners into strong ones.",
   ["Linear and kernel SVMs", "Decision trees: CART, Gini/entropy, regularization", "Bagging, random forests, boosting, stacking"],
   "HOML:5,6,7"),
  ("Dimensionality Reduction & Unsupervised Learning",
   "Reducing feature space and discovering structure without labels — for tabular data and for text.",
   ["Curse of dimensionality; PCA, random projection, LLE", "Clustering: k-means, DBSCAN, Gaussian mixtures", "Anomaly detection; text clustering & topic modeling with embeddings"],
   "HOML:8,9; HLLM:5"),
  ("Data Analysis & Visualization for AI",
   "Exploring, summarizing and visualizing data to drive modeling decisions.",
   ["Exploratory data analysis workflows", "Visualization tools and techniques", "Communicating insights from models"],
   "GB:c5"),
  ("Traditional ML in the LLM Era",
   "When classical ML or deep learning beats an LLM, and how to combine them.",
   ["Choosing between classical ML, DL and LLMs", "Hybrid architectures", "Cost/latency/accuracy trade-offs"],
   "RB:5"),
 ]),

dict(id="m2", title="Deep Learning & Neural Networks", level="Intermediate", hours=14,
 goal="Understand how neural networks learn and master the architectures — CNNs, RNNs, attention, autoencoders, GANs, diffusion, RL — that underpin modern AI.",
 lab="Train a CNN with transfer learning to classify scanned mortgage documents (pay stub, W-2, bank statement, ID), and an LSTM on card-transaction sequences to flag unusual spending. Log learning curves and compare optimizers.",
 topics=[
  ("Artificial Neural Networks with Keras",
   "From biological neurons to perceptrons and multilayer perceptrons, built with the Keras Sequential, Functional and Subclassing APIs.",
   ["Perceptrons, MLPs and backpropagation", "Regression and classification MLPs", "Hyperparameter tuning of neural nets"],
   "HOML:10; GB:c2"),
  ("Training Deep Neural Networks",
   "Techniques that make deep networks train fast and generalize well.",
   ["Vanishing/exploding gradients, initialization, activations", "Batch normalization, gradient clipping", "Optimizers (Momentum, Adam…), learning-rate schedules", "Regularization: dropout, MC dropout, max-norm"],
   "HOML:11"),
  ("Custom Models & Data Pipelines in TensorFlow",
   "Going below Keras: custom losses, layers and training loops, autodiff and efficient input pipelines.",
   ["Custom components and training loops", "TF functions & graphs, autodiff", "tf.data, TFRecord, preprocessing layers"],
   "HOML:12,13,B,D"),
  ("Computer Vision with CNNs",
   "Convolutional architectures for classification, detection and segmentation.",
   ["Convolution and pooling layers", "Classic architectures: LeNet → ResNet → EfficientNet", "Transfer learning, object detection, semantic segmentation"],
   "HOML:14; GB:c3"),
  ("Sequence Models, RNNs & Attention",
   "Processing time series and language with RNNs, LSTMs/GRUs, and the attention mechanism that led to Transformers.",
   ["RNNs, LSTM, GRU, 1D CNNs for sequences", "Encoder–decoder and attention", "From attention to the Transformer"],
   "HOML:15,16"),
  ("Generative Models: Autoencoders, GANs & Diffusion",
   "Learning compressed representations and generating new data.",
   ["Autoencoders and variational autoencoders", "GANs and their training difficulties", "Denoising diffusion models; CLIP and latent representations"],
   "HOML:17; HGAI:3"),
  ("Reinforcement Learning",
   "Agents that learn by interacting with an environment — the foundation of RLHF and of classic agents.",
   ["Policies, rewards, credit assignment", "Policy gradients, Markov decision processes", "Q-learning and Deep Q-Networks"],
   "HOML:18"),
  ("Training & Deploying Models at Scale",
   "Serving TensorFlow models and distributing training across devices.",
   ["TF Serving, cloud deployment, mobile/edge", "GPUs/TPUs and distributed training strategies"],
   "HOML:19"),
 ]),

dict(id="m3", title="ML Systems Design & Classic MLOps", level="Intermediate", hours=12,
 goal="Learn to design reliable, scalable, maintainable ML systems and operate them in production — the engineering discipline that LLMOps builds on.",
 lab="Design doc exercise: write an ML system design for a credit-card fraud model covering data sources, features, training cadence, deployment mode (batch vs online), drift monitoring and retraining triggers.",
 topics=[
  ("ML Systems Overview & Design Principles",
   "When to use ML, how ML in production differs from research, and the requirements of reliable, scalable, maintainable, adaptable systems.",
   ["ML in research vs production", "Business and ML objectives", "Iterative design process; framing ML problems"],
   "DMLS:1,2"),
  ("Data Engineering Fundamentals",
   "Data sources, formats, models, storage engines and dataflow patterns for ML.",
   ["Row vs column formats; relational vs NoSQL", "OLTP vs OLAP, ETL/ELT", "Batch vs stream processing; data lakes and warehouses"],
   "DMLS:3; AAS:1"),
  ("Training Data: Sampling, Labeling & Imbalance",
   "Creating training sets that represent the real world.",
   ["Sampling methods", "Hand labels, weak supervision, active learning", "Class imbalance and data augmentation"],
   "DMLS:4"),
  ("Feature Engineering",
   "Learned vs engineered features and common pitfalls.",
   ["Handling missing values, scaling, encoding", "Feature crosses and embeddings", "Data leakage and feature importance"],
   "DMLS:5"),
  ("Model Development & Offline Evaluation",
   "Selecting, training, debugging and evaluating models before deployment.",
   ["Model selection tips, ensembles", "Experiment tracking and versioning", "Distributed training, AutoML", "Baselines, perturbation, invariance and calibration tests"],
   "DMLS:6"),
  ("Model Deployment & Prediction Service",
   "Getting models into production: batch vs online prediction, compression and edge deployment.",
   ["Deployment myths", "Batch vs online prediction", "Model compression; cloud vs edge"],
   "DMLS:7; HOML:19"),
  ("Data Distribution Shifts & Monitoring",
   "Why models fail in production and how to detect it.",
   ["Covariate, label and concept drift", "Detecting and addressing shifts", "Monitoring and observability metrics"],
   "DMLS:8"),
  ("Continual Learning & Testing in Production",
   "Keeping models fresh and safely validating new versions.",
   ["Stateless vs stateful retraining", "Shadow deployment, A/B tests, canaries", "Interleaving experiments and bandits"],
   "DMLS:9"),
  ("MLOps Infrastructure & Tooling",
   "The storage, compute, platform and development environment that ML teams rely on.",
   ["Development environment and containers", "Resource management, schedulers, orchestrators", "ML platforms: model store, feature store", "Build vs buy"],
   "DMLS:10; RB:6"),
  ("The Human Side of Machine Learning",
   "User experience, team structure and responsible AI in ML systems.",
   ["UX for probabilistic systems", "Team structure and cross-functional work", "Responsible AI frameworks"],
   "DMLS:11"),
 ]),

dict(id="mlops", title="MLOps in Practice — Playbooks", level="Intermediate → Advanced", hours=18,
 goal="Apply MLOps hands-on: how data scientists and MLOps engineers split the work, how to choose methods and model file formats, and how to use AutoML, MLflow, champion/challenger promotion, Databricks batch and real-time serving, and Azure AKS to run ML and RAG/LLM apps in production.",
 lab="Train 10 challenger configurations as MLflow runs, pick the best by F1, and promote it with Unity Catalog aliases if it beats the champion. Then deploy the champion both as a nightly Databricks batch job and as a Model Serving endpoint called from a FastAPI service on AKS, with CI/CD, monitoring and a go-live checklist.",
 topics=[
  ("Data Scientist vs MLOps Engineer — Roles & Collaboration",
   "Who owns what across the ML lifecycle, where the roles overlap, and how to hand work over cleanly.",
   ["Responsibilities of each role, side by side", "Where responsibilities overlap; RACI matrix", "Common anti-patterns and friction points", "A day in the life: an example incident", "Checklist for a healthy DS/MLOps handoff"],
   "GEN-ROLES:1,2,3,4,12,13,14,15,16"),
  ("The ML Lifecycle: Build → Operationalize → Maintain → Monitor",
   "The four phases of a production model, with the tools and handoff artifacts each phase relies on.",
   ["Activities and artifacts in each phase", "Automation, testing and the feedback loop", "Shared tooling and handoff artifacts", "Platform deep dive: Databricks and Snowflake"],
   "GEN-ROLES:5,6,7,8,9,10,11"),
  ("Choosing an ML Method — Practitioner's Cheat Sheet",
   "A quick reference to the leading ML methods and how to pick one for a problem.",
   ["scikit-learn, XGBoost/LightGBM/CatBoost and deep-learning libraries", "k-NN, Naive Bayes, gradient-boosted trees in practice", "Evaluation and hyperparameter tuning", "Library support matrix and decision guide"],
   "GEN-METHODS:1,5,6,8,9,16,17,18"),
  ("ML Model File Formats & Serialization",
   "How trained models are saved, shared and loaded, and which format to use for each runtime.",
   ["pickle/joblib, SavedModel/H5, PyTorch .pt and TorchScript", "safetensors, ONNX, GGUF for quantized LLMs", "Native tree-ensemble formats, PMML, MLflow MLmodel, mobile/edge formats", "Security: the pickle problem; choosing a format"],
   "GEN-FILES:0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16"),
  ("AutoML — Concepts, Baselines & Leaderboards",
   "What AutoML searches, how it compares with a hand-built baseline, and how to read its results.",
   ["Core concepts and why data scientists use AutoML", "Building a hand-made scikit-learn baseline", "What AutoML actually searches", "Reading the leaderboard; baseline vs AutoML head to head"],
   "GEN-AUTOML:0,1,2,3,4,5,6,7,8"),
  ("AutoML in Production — Explainability, Guardrails & Tools",
   "Taking an AutoML winner to production responsibly, in a regulated domain.",
   ["Explaining recommendations per customer", "Guardrails for regulated advice", "Where the data scientist still adds value", "Productionizing the winner; AutoML vs MLflow; tool landscape"],
   "GEN-AUTOML:9,10,11,12,13,14,15,16"),
  ("Experiment Tracking & Model Registry with MLflow + Unity Catalog",
   "Making models reproducible and governed: runs, a single pipeline artifact, a pyfunc wrapper, and a registry with aliases.",
   ["Making the model production-shaped (one Pipeline, a pyfunc wrapper)", "Tracking runs and registering in Unity Catalog", "Repo layout and Databricks Asset Bundles", "Running many training configs as MLflow runs"],
   "GEN-PRODML:1,2,3; GEN-CHAMP:6"),
  ("Champion vs Challenger — Automated Model Selection & Promotion",
   "An automated loop that trains challengers, compares them with the production champion, and promotes safely.",
   ["Core concepts and why Databricks + MLflow", "Data prep, splits and challenger configurations", "Evaluating by F1 and comparing to the champion", "Promoting via aliases; automating with Databricks Workflows", "Guardrails: don't auto-promote blindly"],
   "GEN-CHAMP:0,2,3,4,5,7,8,9,10,11,15,16"),
  ("Batch Scoring & Real-Time Model Serving on Databricks",
   "Two ways to run the same model artifact: a scheduled batch job and a low-latency endpoint.",
   ["Batch vs real-time trade-offs", "Path A: batch scoring job with spark_udf and MERGE", "Path B: Model Serving endpoint, autoscaling, inference tables"],
   "GEN-PRODML:0,4,5"),
  ("Serving Models via FastAPI on AKS & Environment Configuration",
   "Calling Databricks models from an application service, and handling configuration correctly.",
   ["FastAPI on AKS calling a serving endpoint", "Environment variables: where they live and how they take precedence", "\"I want to…\" change scenarios playbook"],
   "GEN-PRODML:6,7,8"),
  ("CI/CD & Model Promotion Pipelines",
   "Automating build, test, deploy and promotion of models and ML apps.",
   ["CI/CD and model promotion on Databricks", "CI/CD for containerized apps", "GitHub best practices and a Jenkins promotion pipeline"],
   "GEN-PRODML:9; GEN-PRODRAG:8,9"),
  ("Production Monitoring, Drift & Inference Explainability",
   "Keeping production models healthy and explainable.",
   ["Monitoring, operations and re-triggering retraining", "Why drift happens", "Logging inputs, outputs and similar training records for explanations"],
   "GEN-CHAMP:12,13,14; GEN-PRODML:10"),
  ("Productionizing a RAG / LLM App on AKS — Build & Deploy",
   "Taking a FastAPI RAG prototype to production on Azure Kubernetes Service.",
   ["Capacity planning: do the math first", "Production-ready code and containerization", "Provisioning Azure infrastructure as code", "Kubernetes workload manifests"],
   "GEN-PRODRAG:0,1,2,3,4,5"),
  ("Scaling, Observability & Security on AKS",
   "Running an LLM service for 1,000+ concurrent users safely.",
   ["Scaling and performance tuning (HPA, connection pools, rate limits)", "Observability: logs, metrics, traces", "Security: identity, secrets, network"],
   "GEN-PRODRAG:6,7,10"),
  ("Reliability, Cost, Environments & Go-Live",
   "The operational checklist for launching and running ML and LLM services.",
   ["Reliability, high availability and disaster recovery", "Cost management", "Dev/test/prod environments and rollout sequence", "Go-live checklists"],
   "GEN-PRODRAG:11,12,13,14,15; GEN-PRODML:11"),
 ]),

dict(id="m4", title="Large Language Models & Transformers", level="Intermediate", hours=12,
 goal="Understand what LLMs are, how they are built (pre-training, post-training, sampling), and how to choose and use them for language tasks.",
 lab="Use Hugging Face to tokenize text with 3 different tokenizers, inspect embeddings, visualize attention, then build a zero-shot and an embedding-based classifier that routes credit-card customer complaints (billing dispute, fraud, fees, rewards) and compare them.",
 topics=[
  ("Introduction to Large Language Models",
   "A recent history of language AI and what LLMs can (and cannot) do.",
   ["From bag-of-words to Transformers", "Representation vs generative models", "Responsible LLM development; running models locally"],
   "HLLM:1; RB:3; GB:b1"),
  ("Tokens & Embeddings",
   "How text becomes numbers: tokenization schemes and embedding spaces.",
   ["Tokenizer types: word, subword (BPE, WordPiece), character, byte", "Token vs text embeddings", "Word2vec, contrastive training, embeddings for recommendation"],
   "HLLM:2"),
  ("Inside the Transformer",
   "The architecture behind every modern LLM.",
   ["Self-attention, multi-head attention", "Encoder, decoder and encoder–decoder models", "Forward pass, KV cache, positional embeddings", "Recent improvements to the architecture"],
   "HLLM:3; HGAI:2; HOML:16"),
  ("How Foundation Models Are Built",
   "Training data, model architecture & size, post-training and sampling — and how each shapes behavior.",
   ["Training data and multilinguality", "Scaling laws and model size", "Post-training: SFT and preference fine-tuning (RLHF)", "Sampling: temperature, top-k, top-p, structured outputs"],
   "AIE:2; GDP:1"),
  ("Model Selection: Open vs Proprietary",
   "Choosing the right model for a task under cost, latency, quality and privacy constraints.",
   ["Evaluation-driven model selection", "Build vs buy; open-source vs API models", "Model types and engineering models into systems"],
   "AIE:4; BAA:1,2; AAE:15"),
  ("Using Pretrained Models for Classification & Clustering",
   "Representation and generative models applied to classic NLP tasks.",
   ["Task-specific vs embedding-based classification", "Zero-shot classification", "Text clustering and BERTopic"],
   "HLLM:4,5"),
  ("Multimodal Large Language Models",
   "Models that see and hear as well as read.",
   ["Vision Transformers", "Multimodal embeddings (CLIP)", "Multimodal text generation (BLIP-2, VLMs)"],
   "HLLM:9; HGAI:10"),
 ]),

dict(id="m5", title="Prompt Engineering & Controlled Generation", level="Beginner → Intermediate", hours=10,
 goal="Treat prompting as an engineering discipline: design, version, optimize and defend prompts, and control the style and structure of model outputs.",
 lab="Build a structured-extraction service with LangChain that pulls applicant, vehicle, income and loan-term fields from auto-loan applications: few-shot prompt + JSON schema output, add a reflection step, then try a prompt-injection attack hidden in an uploaded document and defend against it.",
 topics=[
  ("Prompting Fundamentals & Best Practices",
   "The anatomy of a prompt and practices that make outputs reliable.",
   ["Instructions, context, examples and output format", "In-context learning: zero-shot and few-shot", "System vs user prompts; prompt versioning"],
   "AIE:5; HLLM:6; RB:2; EVAL:2"),
  ("Reasoning Techniques: Chain-of-Thought & Tree-of-Thoughts",
   "Prompting patterns that improve multi-step reasoning.",
   ["Limits of LLM reasoning", "Chain of Thought (Pattern 13)", "Tree of Thoughts (Pattern 14)", "Self-consistency"],
   "GDP:5; HLLM:6"),
  ("Controlling Style & Structure of Output",
   "Patterns for forcing formats, grammars and styles.",
   ["Logits masking and grammar-constrained decoding", "Style transfer, reverse neutralization, content optimization", "Template generation and assembled reformat"],
   "GDP:2,9; HLLM:7"),
  ("Reliability Patterns: Reflection, LLM-as-Judge & Prompt Optimization",
   "Improving output quality with self-critique and automated prompt search.",
   ["LLM-as-Judge (Pattern 17)", "Reflection (Pattern 18)", "Dependency injection (Pattern 19)", "Prompt optimization, e.g. DSPy (Pattern 20)"],
   "GDP:6"),
  ("Defensive Prompt Engineering",
   "Protecting applications from jailbreaks, prompt injection and information extraction.",
   ["Proprietary prompts and reverse engineering", "Direct and indirect prompt injection", "Defenses at prompt, model and system level"],
   "AIE:5"),
  ("Context Engineering",
   "Deciding what goes into the context window, in what order, and when.",
   ["Layered context windows", "Salient context routing and temporal context", "Policy-aware context injection; drift detection"],
   "AAE:12; BAA:5"),
  ("Building Your First LLM Applications",
   "Wiring models, prompts and output parsers into applications using APIs and LangChain.",
   ["LLM APIs and chat models", "LangChain runnables & LCEL", "Structured output, streaming, batching", "Patterns to make the most of LLMs"],
   "LC:1,8,11; RB:2; CCM:3"),
 ]),

dict(id="m6", title="Retrieval-Augmented Generation (RAG)", level="Intermediate", hours=14,
 goal="Ground LLMs in your own data: index, retrieve, re-rank and generate trustworthy answers — then evolve basic RAG into graph-based and agentic RAG.",
 lab="Build a 'chat with your docs' RAG app over mortgage underwriting guidelines: chunk and embed the guideline PDFs into a vector store, add query rewriting and re-ranking, return citations, and measure retrieval recall@k.",
 topics=[
  ("RAG Fundamentals",
   "Why retrieval beats re-training for knowledge, and the canonical retrieve-then-generate architecture.",
   ["Why LLMs need external knowledge", "Basic RAG pattern (Pattern 6)", "Retrieval algorithms: term-based vs embedding-based", "End-to-end RAG example"],
   "AIE:6; GDP:3; HLLM:8; ARAG:3; HGAI:C"),
  ("Indexing Your Data",
   "Loading, splitting, embedding and storing documents for retrieval.",
   ["Document loaders and text splitters / chunking", "Embedding models and vector stores (PGVector etc.)", "Semantic indexing and indexing at scale (Patterns 7–8)", "Multi-vector, RAPTOR, ColBERT indexing"],
   "LC:2; GDP:3"),
  ("Advanced Retrieval & Query Transformation",
   "Making retrieval smarter before and after the search.",
   ["Query rewriting, multi-query, RAG-Fusion, HyDE", "Query routing and query construction (text-to-SQL, metadata filters)", "Index-aware retrieval and node post-processing / re-ranking (Patterns 9–10)"],
   "LC:3; GDP:4"),
  ("Trustworthy Generation & Deep Search",
   "Producing grounded, cited answers and iterative multi-hop research.",
   ["Citations and grounding (Pattern 11)", "Deep search (Pattern 12)", "Handling conflicting or missing evidence"],
   "GDP:4"),
  ("Knowledge Graphs, GraphRAG & Knowledge Engineering",
   "Structured knowledge for agents: graphs, lifecycle and governance of knowledge sources.",
   ["Semantic memory and vector stores", "GraphRAG", "Knowledge sources, lifecycle, representation", "Policy-aware retrieval orchestration"],
   "BAA:6; AAE:11"),
  ("Agentic RAG",
   "Letting agents decide when, where and how to retrieve.",
   ["From static RAG to agentic RAG", "Architectural patterns for agentic RAG", "Integrating RAG into agentic workflows", "Building a question-answering agentic system"],
   "ARAG:1,4; ARM:2,3,5"),
  ("Custom Text Embedding Models",
   "Training and fine-tuning embedding models for your domain.",
   ["Contrastive learning, SBERT", "Fine-tuning embeddings, augmented SBERT", "Unsupervised embedding learning (TSDAE)"],
   "HLLM:10"),
 ]),

dict(id="m7", title="Fine-Tuning & Dataset Engineering", level="Advanced", hours=12,
 goal="Know when to fine-tune, how to do it efficiently (PEFT/LoRA/QLoRA), and how to build the datasets that make fine-tuning work.",
 lab="Fine-tune a small open model with QLoRA on a retirement-planning Q&A instruction dataset you curate (with synthetic augmentation), then compare base vs tuned on a held-out eval set.",
 topics=[
  ("When to Fine-Tune (vs Prompting vs RAG)",
   "A decision framework for adapting models.",
   ["Reasons to and not to fine-tune", "Fine-tuning vs RAG", "Non-parametric vs parametric learning in agents"],
   "AIE:7; BAA:7"),
  ("Parameter-Efficient Fine-Tuning & Memory Bottlenecks",
   "Fine-tuning large models on modest hardware.",
   ["Memory math: parameters, gradients, optimizer states", "Quantization and mixed precision", "LoRA, QLoRA, adapters (Pattern 15)", "Model merging and multi-task fine-tuning"],
   "AIE:7; GDP:5; HGAI:6,B"),
  ("Fine-Tuning Representation Models",
   "Adapting BERT-style models for classification and NER.",
   ["Supervised classification fine-tuning", "Few-shot classification with SetFit", "Continued pre-training with masked LM", "Named-entity recognition"],
   "HLLM:11"),
  ("Fine-Tuning Generation Models",
   "Instruction tuning and preference alignment for chat models.",
   ["Supervised fine-tuning (SFT)", "Instruction tuning with QLoRA", "Preference tuning: reward models, PPO, DPO", "Evaluating generative models"],
   "HLLM:12; HGAI:6"),
  ("Dataset Engineering",
   "Curating, augmenting, synthesizing and processing data for AI models.",
   ["Data quality, coverage and quantity", "Data augmentation and synthetic data", "Evol-Instruct (Pattern 16)", "Deduplication, cleaning, formatting"],
   "AIE:8; GDP:5; DMLS:4"),
  ("Small Language Models & Distillation",
   "Getting big-model quality at small-model cost.",
   ["Small Language Model pattern (Pattern 24)", "Distillation and task-specific models", "Choosing SLMs for edge and cost constraints"],
   "GDP:8"),
 ]),

dict(id="m8", title="Generative Media: Images, Diffusion & Audio", level="Intermediate", hours=8,
 goal="Generate and edit images and audio with open models: diffusion, Stable Diffusion, conditioning and fine-tuning.",
 lab="Generate images with Stable Diffusion, apply ControlNet conditioning, then fine-tune with DreamBooth/LoRA on 10 images of your bank's card designs to generate on-brand marketing visuals for a new rewards card.",
 topics=[
  ("Introduction to Generative Media",
   "Generating images, text and audio with open models, and the tools ecosystem.",
   ["Pipelines for image, text and audio generation", "Open-source tooling (Hugging Face, diffusers)", "AI platforms for creators"],
   "HGAI:1,A; GB:b2,a2"),
  ("Diffusion Models & Stable Diffusion",
   "How diffusion models learn to denoise, and how Stable Diffusion conditions on text.",
   ["Noise schedules, training and sampling", "Latent diffusion and the VAE", "Classifier-free guidance, text conditioning", "SDXL and newer variants"],
   "HGAI:4,5; HOML:17"),
  ("Fine-Tuning Stable Diffusion",
   "Teaching image models new styles and concepts.",
   ["Full fine-tuning", "DreamBooth", "LoRA for diffusion; giving models new capabilities"],
   "HGAI:7"),
  ("Creative Applications of Text-to-Image",
   "Image editing, inpainting, ControlNet, image-to-image and creative use cases.",
   ["Image-to-image, inpainting", "Prompt weighting and editing", "ControlNet and image variations", "AI in arts & design"],
   "HGAI:8; GB:a3"),
  ("Generating Audio",
   "Speech recognition, text-to-speech and music generation.",
   ["Audio representations and spectrograms", "ASR with Whisper", "Text-to-speech and text-to-audio/music", "Evaluating audio generation"],
   "HGAI:9"),
  ("Frontiers of Generative AI",
   "Rapidly advancing areas and advanced GenAI concepts.",
   ["Preference optimization for diffusion", "Long context, mixture of experts", "Video and multimodal generation", "Advanced GenAI concepts"],
   "HGAI:10; GB:b2"),
 ]),

dict(id="m9", title="AI Agents: Foundations & Design", level="Intermediate", hours=16,
 goal="Understand what makes a system 'agentic' and learn to design single agents with tools, memory, planning and good user experience.",
 lab="Build a LangGraph auto-loan processing agent with 3 tools (credit-bureau lookup, payment calculator, loan-origination REST API), short- and long-term memory, and a human-in-the-loop approval step before any decision or write action.",
 topics=[
  ("From Generative AI to Agentic AI",
   "What agents are, why reactive AI is giving way to autonomous systems, and the types of agents.",
   ["Definitions: workflows vs agents", "Stages of interaction evolution", "Types of agents and autonomy levels", "Synchronous vs asynchronous agents"],
   "BP:1,2; BAA:1; AAE:i; ARM:1; CCM:1; AIE:6"),
  ("Anatomy of an Agent System",
   "The core components every agent needs and the trade-offs between them.",
   ["Model, tools, memory, orchestration", "Agent 'brains' and intelligence", "Architecture design patterns and best practices"],
   "BAA:2; BP:3; GDP:1"),
  ("Designing & Building Your Agent",
   "From blueprint to working product.",
   ["Agent blueprint: goals, persona, guardrails", "Hands-on agent build", "Agentic AI for developers"],
   "BP:4,5; RB:4"),
  ("Tool Use, Function Calling & Code Execution",
   "Letting models take action in the world.",
   ["Tool calling (Pattern 21) and code execution (Pattern 22)", "Tool selection, execution and topologies", "Automated tool development", "External actions and integrations"],
   "BAA:4,5; GDP:7; ARAG:8; CREW:5"),
  ("Planning, Task Chaining & the Reasoning Loop",
   "How agents plan, decompose and know when to stop.",
   ["Task chaining and dynamic planning", "Engineering the reasoning loop", "Failure modes: loops, drift, premature stop"],
   "ARAG:6; AAE:14"),
  ("Agent Memory",
   "Short-term, long-term, episodic and semantic memory for agents.",
   ["Memory models and knowledge retention", "Long-term memory (Pattern 28)", "Memory storage, compression, expiry", "Adding memory with LangGraph"],
   "BAA:6; AAE:13; ARAG:7; LC:4; GDP:8"),
  ("Cognitive Architectures with LangGraph",
   "Router, chain and agent architectures and their implementations.",
   ["LLM call, chain, router architectures", "Agent architecture and tool-calling agent", "Reflection, subgraphs, multi-agent, structured output", "Streaming and interruption"],
   "LC:5,6,7; ARM:2"),
  ("UX & Human–Agent Collaboration",
   "Designing interactions people trust.",
   ["Interaction modalities", "Communicating capabilities and uncertainty", "Roles, autonomy levels and escalation", "Trust in interaction design"],
   "BAA:3,13"),
  ("Learning & Improving Agents",
   "Tuning, evaluating and evolving agents over time.",
   ["Feedback pipelines and experimentation", "Continuous learning", "Tuning and evolving agents"],
   "BAA:7,11; BP:6"),
 ]),

dict(id="m10", title="Multi-Agent Systems & Frameworks", level="Advanced", hours=14,
 goal="Decide when one agent is not enough, and design, orchestrate and operate teams of agents with CrewAI, AutoGen, LangGraph and custom architectures.",
 lab="Build a CrewAI mortgage-processing crew (document checker, income/DTI analyst, underwriting-guideline checker, summary writer) that produces a cited loan-file review; then re-implement the orchestration in LangGraph and compare.",
 topics=[
  ("Multi-Agent Foundations",
   "When to add agents and the principles of designing modular agents with roles.",
   ["How many agents do I need?", "Roles and responsibilities", "Multi-agent collaboration (Pattern 23)", "Building blocks of multi-agent systems"],
   "MAS:1,3; BAA:8; ARAG:2; GDP:7"),
  ("Agent Communication Protocols",
   "How agents talk to each other — messages, protocols and buses.",
   ["Message passing, blackboards, event buses", "Agent protocols: MCP, A2A, ACP, ANP", "Protocol engineering maturity"],
   "MAS:4; AAE:8; BAA:8"),
  ("Orchestration & Workflow Tools",
   "Coordinating agents and tasks reliably.",
   ["Orchestration patterns and workflow engines", "Actor frameworks (Ray, Orleans, Akka)", "Composable agentic workflows", "Scalable AI pipelines"],
   "MAS:5; BAA:5,8; GDP:10; CCM:6"),
  ("CrewAI in Practice",
   "Agents, tasks, crews and processes in CrewAI.",
   ["What CrewAI is and core concepts", "Getting started and building multi-agent workflows", "Designing multi-agent workflows for RAG"],
   "CREW:1,2,3,4; ARAG:5"),
  ("AutoGen & the Agent Framework Landscape",
   "Comparing frameworks and avoiding vendor lock-in.",
   ["AutoGen for multi-agent orchestration", "Agentic frameworks overview", "Framework battlefield and lock-in"],
   "CCM:4; BAA:1; AAE:4"),
  ("Advanced Multi-Agent Architectures",
   "Hierarchical, swarm and collective-intelligence designs.",
   ["Agent teams and collective intelligence", "Autonomous research assistant with multi-agent collaboration", "Advanced architectures and future directions"],
   "MAS:9; CCM:7; BP:7; ARM:6"),
  ("Agents in Business Workflows",
   "Applying agent teams to real organizational problems.",
   ["Implementing agents in business workflows", "Agents for teams & organizations", "Enterprise AI copilot project", "Productivity hacks and real-world scenarios"],
   "CREW:6,7; BP:8,10; ARM:7"),
 ]),

dict(id="m11", title="Model Context Protocol (MCP)", level="Intermediate → Advanced", hours=12,
 goal="Build, secure and ship MCP servers and clients so any agent can use your tools, resources and prompts through a standard protocol.",
 lab="Write an MCP server in Python for credit-card servicing, with a tool (look up recent transactions by card token), a resource (fee schedule) and a prompt (dispute intake), over Streamable HTTP; connect it to Claude Code and to a custom client; add OAuth-based auth.",
 topics=[
  ("Introduction to MCP",
   "Why MCP exists and its core architecture.",
   ["The integration problem MCP solves", "Hosts, clients and servers", "Tools, resources and prompts"],
   "MCP:1,2; ARM:2"),
  ("MCP in Agentic Systems",
   "Using MCP as the connective tissue of agent platforms.",
   ["Integrating MCP into agentic systems", "Claude Code and MCP", "MCP in practice"],
   "ARM:4; CCM:2,5"),
  ("Building & Testing MCP Servers",
   "Creating servers with the Python SDK and testing them with the Inspector.",
   ["Server primitives and decorators", "Testing with MCP Inspector", "Advanced servers: low-level API, notifications"],
   "MCP:3,6"),
  ("MCP Transports: stdio, SSE & Streamable HTTP",
   "Choosing and implementing the right transport.",
   ["stdio for local tools", "Server-Sent Events servers", "Streamable HTTP and session management"],
   "MCP:4,5"),
  ("Building Clients & Consuming Servers",
   "Writing MCP clients and integrating LLMs with server capabilities.",
   ["Client sessions and capability discovery", "Connecting LLMs to MCP tools", "Consuming third-party servers"],
   "MCP:7,8"),
  ("Sampling & Elicitation",
   "Advanced protocol features where servers ask the client's LLM or the user for input.",
   ["Sampling: server-initiated LLM calls", "Elicitation: asking the user for structured input"],
   "MCP:9,10"),
  ("Securing MCP Applications",
   "Authentication, authorization and threat mitigation.",
   ["OAuth 2.1 and token handling", "Tool poisoning and prompt-injection risks", "Least privilege for servers"],
   "MCP:11"),
  ("MCP Apps in Production",
   "Deploying, scaling and operating MCP servers.",
   ["Deployment and hosting", "Scaling agentic systems", "Web development with modern Python"],
   "MCP:12; ARM:9"),
 ]),

dict(id="m12", title="AI-Assisted Software Development with Claude Code", level="Beginner → Advanced", hours=10,
 goal="Use an agentic coding assistant productively and safely — from setup and prompting to subagents, hooks, team workflows and multi-agent coding systems.",
 lab="Use Claude Code to add a feature with tests to an existing repo (for example an amortization-schedule endpoint in a mortgage-servicing API): write a CLAUDE.md, create a custom subagent for code review, add a hook, and connect an MCP server.",
 topics=[
  ("Getting Started & Your AI Dev Environment",
   "Installing and configuring Claude Code and an AI-enhanced development environment.",
   ["Installation, authentication, first session", "Claude Code architecture and APIs", "VS Code, Jupyter, Git and cloud/API setup for AI work"],
   "CC:i,1; MAS:2; RB:1"),
  ("Effective Prompting for Coding",
   "Getting precise, high-quality code from an AI assistant.",
   ["Context-rich requests", "Iterative refinement", "Planning before coding"],
   "CC:2"),
  ("Mastering Subagents",
   "Delegating work to specialized subagents.",
   ["Creating and configuring subagents", "Roles and responsibilities for coding agents", "Parallelism and isolation"],
   "CC:3; MAS:3"),
  ("Files, Projects & Large-Scale Codebases",
   "Managing context in big repositories.",
   ["Project memory (CLAUDE.md) and file management", "Building large-scale projects", "Refactoring and architecture work"],
   "CC:4,8"),
  ("Testing & Debugging with AI",
   "Using AI to write tests, find bugs and observe agent behavior.",
   ["Test generation and TDD with AI", "Debugging workflows", "Debugging and observability in agent systems"],
   "CC:5; MAS:6"),
  ("Team Collaboration & Power-User Features",
   "Scaling AI-assisted development across a team.",
   ["Shared configuration and conventions", "Hooks, slash commands, MCP integrations", "Code review and CI workflows"],
   "CC:6,7"),
  ("Best Practices, Pitfalls & Troubleshooting",
   "What works, what fails, and how to recover.",
   ["Common pitfalls and anti-patterns", "Performance optimization", "Troubleshooting common issues"],
   "CC:9,A; MAS:8"),
  ("Real-World Coding Use Cases & the Future of AI Development",
   "Applied multi-agent coding systems and where AI-assisted development is heading.",
   ["Real-world coding use cases", "The future of AI-assisted development"],
   "MAS:7; CC:10"),
 ]),

dict(id="m13", title="Evaluating AI Systems", level="Intermediate → Advanced", hours=14,
 goal="Measure what matters: error analysis, LLM-as-judge, RAG and agent evaluation, human review and evals in CI/CD.",
 lab="Collect 100 traces from your mortgage-guidelines RAG app or auto-loan agent, do open + axial coding to find failure modes, build an LLM-as-judge for the top failure mode, validate it against human labels (TPR/TNR), and wire it into CI.",
 topics=[
  ("Why Evaluation Is Hard & the Evaluation Lifecycle",
   "Challenges of evaluating open-ended systems and a lifecycle to tame them.",
   ["Challenges of evaluating foundation models", "The three gulfs: comprehension, specification, generalization", "Analyze → Measure → Improve lifecycle"],
   "EVAL:1,2; AIE:3"),
  ("Evaluation Metrics & Methods",
   "From language-modeling metrics to exact and comparative evaluation.",
   ["Perplexity, cross-entropy", "Exact evaluation: functional correctness, similarity", "Comparative evaluation and model ranking"],
   "AIE:3"),
  ("Error Analysis",
   "Reading traces to discover how your system actually fails.",
   ["Building a starting dataset of traces", "Open coding and axial coding", "EDA, clustering and semantic search over traces"],
   "EVAL:3,11"),
  ("Collaborative Evaluation & Human Review",
   "Annotation workflows, agreement and review interfaces.",
   ["Collaborative annotation and inter-annotator agreement", "Alignment sessions and escalation", "Custom review interfaces"],
   "EVAL:4,10"),
  ("LLM-as-Judge & Automated Evaluators",
   "Building judges you can trust.",
   ["Defining the right metrics", "Writing and refining judge prompts", "Data splits; estimating true success rates with imperfect judges", "AI as a judge: strengths and limitations"],
   "EVAL:5; AIE:3; GDP:6"),
  ("Evaluation Criteria, Model Selection & Eval Pipelines",
   "Designing an evaluation pipeline for your application.",
   ["Domain capability, generation, instruction-following, cost/latency criteria", "Public benchmarks and their limits", "Designing an evaluation pipeline"],
   "AIE:4"),
  ("Evaluating RAG",
   "Measuring retrieval and generation quality separately.",
   ["Synthetic query–answer generation", "Retrieval metrics: recall@k, MRR, NDCG", "Chunking evaluation; faithfulness and relevance"],
   "EVAL:7; ARAG:9"),
  ("Evaluating Multi-Turn Conversations, Tools & Agents",
   "Evaluation for complex, multi-step systems.",
   ["Session, turn and component-level evaluation", "Evaluating tool calls and debugging multi-step traces", "Component vs holistic agent evaluation", "Adversarial and security evaluation"],
   "EVAL:6,8; BAA:9; BP:6"),
  ("Testing, CI/CD for LLM Apps & Agentic QA",
   "Guarding against regressions and continuously improving.",
   ["Eval suites in CI, online monitoring", "Testing LangChain apps: evaluation, monitoring", "Degradation testing (Pattern 27)", "Agentic quality assurance"],
   "EVAL:9; LC:10; GDP:8; AAE:21"),
  ("Improving LLM Agents",
   "Turning eval findings into accuracy and cost wins.",
   ["Accuracy optimization", "Cost optimization", "Choosing an improvement strategy"],
   "EVAL:12"),
 ]),

dict(id="m14", title="AI Architecture, Deployment & LLMOps", level="Advanced", hours=16,
 goal="Architect, deploy, optimize, observe and operate AI and agentic systems in production.",
 lab="Containerize your RAG/agent app, deploy it behind an API with caching and rate limits, instrument it with OpenTelemetry traces, and build a dashboard for latency, cost and quality.",
 topics=[
  ("AI System Architecture Fundamentals",
   "Architecting AI-enabled systems: microservices, deployment paradigms, cloud and the role of the architect.",
   ["The case for architecture and the architectural cycle", "Microservices and modern deployment paradigms", "Taming software complexity", "The AI engineering architecture (gateway, cache, guardrails)"],
   "AAS:1,2,3; AIE:10"),
  ("Conceptual Design & Requirements for AI Systems",
   "CONOPS, business case, scenarios, and pipeline requirements.",
   ["Concept of operations and use cases", "Development vs production pipelines", "Data store requirements; architecture patterns and tactics", "Design, integration and testing"],
   "AAS:4,5,6"),
  ("Case Study: Architecting a GenAI System",
   "An end-to-end knowledge-management GenAI architecture.",
   ["Aligning business and technical objectives", "Core components and workflow", "Key architectural principles and future directions"],
   "AAS:7,8"),
  ("The Agentic Stack & Maturity Model",
   "Why agents fail in production and the engineering discipline that fixes it.",
   ["Ten fault lines of fragile agents", "Non-negotiables of agentic AI engineering", "The agentic stack and maturity ladder"],
   "AAE:1,2,3,4"),
  ("Inference Optimization",
   "Making models faster and cheaper to serve.",
   ["Latency/throughput metrics, bottlenecks", "Quantization, distillation, speculative decoding", "Batching, KV-cache, prompt caching (Pattern 25)", "Inference optimization pattern (Pattern 26); memory requirements"],
   "AIE:9; GDP:8; HGAI:B"),
  ("Deploying LLM & Agentic Applications",
   "Launching AI applications into production.",
   ["LangGraph platform and deployment prerequisites", "Deploying and scaling agentic systems", "Managing autonomous AI systems", "Cloud, DevOps and MLOps for AI"],
   "LC:9; ARM:9; CCM:8; RB:6; BP:11"),
  ("Agent Runtime Environment & AgentOps",
   "Operating agents: runtime substrate, lifecycle control and automation pipelines.",
   ["Contained execution and lifecycle control", "Runtime contract binding", "AgentOps maturity and automation", "From reactive to proactive operations"],
   "AAE:5,20"),
  ("Observability & Monitoring",
   "Seeing what agents do and catching drift.",
   ["Monitoring stacks and OpenTelemetry instrumentation", "Identity-linked, structured logs", "Visualization, alerting, user feedback as signal", "Evaluation and monitoring of agentic systems"],
   "AAE:7; BAA:10; ARAG:9; MAS:6"),
  ("User Feedback & Improvement Loops",
   "Closing the loop from production back to development.",
   ["Explicit and implicit feedback design", "Feedback pipelines and experimentation", "Optimizing agentic workflows"],
   "AIE:10; BAA:11; ARM:8"),
 ]),

dict(id="m15", title="Responsible AI, Security & Governance", level="All levels", hours=10,
 goal="Build AI that is safe, secure, fair and compliant — from guardrails and threat models to governance and trust engineering.",
 lab="Threat-model your auto-loan agent (STRIDE + prompt injection + tool abuse), add input/output guardrails and scoped credentials, run a fair-lending check on its recommendations across applicant groups, and write a one-page governance policy with human approval points.",
 topics=[
  ("Ethics, Bias & Responsible AI",
   "Fairness, transparency, privacy and inclusive AI.",
   ["Bias and fairness", "Transparency, privacy and accountability", "Inclusivity and diversity in AI", "Ethics in the AI engineering role"],
   "GB:a6,a7,b6,c6; RB:1; DMLS:11"),
  ("Guardrails & Safeguards",
   "Patterns to keep outputs safe and on-policy.",
   ["Guardrails (Pattern 32)", "Self-check (Pattern 31)", "Input/output filtering; overcoming GenAI challenges"],
   "GDP:9; GB:b5"),
  ("Securing Agentic Systems",
   "The unique threat surface of autonomous agents.",
   ["Emerging threat vectors; securing foundation models", "Protecting data in agentic systems", "Identity, scoped access, runtime policy enforcement", "Ethics, security and risks of multi-agent AI"],
   "BAA:12; AAE:6; CREW:9"),
  ("Governance, Trust & Compliance",
   "Embedding policy, approvals and trust into agent operations.",
   ["Agentic governance engineering", "Trust engineering framework", "Trustworthy taskmasters: ethics, governance and safety", "Trust, governance and compliance in human–agent teams"],
   "AAE:9,10; BP:9; BAA:13"),
  ("Standards & Regulation",
   "Engineering for compliance in AI architectures.",
   ["Governance and compliance in AI architectures", "Standards and regulations for agentic systems"],
   "AAS:2; AAE:24"),
 ]),

dict(id="m16", title="AI Strategy, Product, Teams & Careers", level="All levels", hours=8,
 goal="Connect AI engineering to business value: choose use cases, measure impact, organize teams and grow your AI career.",
 lab="Write a one-page AI product brief for a financial-services use case (for example a retirement-planning copilot for advisors): use case, success metrics, build/buy decision, ROI estimate, team roles and risks — then present it as a 5-minute pitch.",
 topics=[
  ("Planning AI Applications & Use Cases",
   "Identifying where AI adds value and planning applications.",
   ["Foundation model use cases", "Planning AI applications and milestones", "AI for business growth"],
   "AIE:1; GB:a4,b3,c4; AAS:4"),
  ("Agentic Product Management & Measuring Impact",
   "Deciding what to build, building moats and measuring ROI.",
   ["The agentic product stack", "Moats and agentic economics", "Measuring impact"],
   "AAE:22; CREW:8"),
  ("Building AI & Agentic Teams",
   "Roles, structures and skills for AI teams.",
   ["Core roles in agentic teams", "Team blueprints and enterprise archetypes", "Organizing for success; CrewAI for organizations"],
   "AAE:23; BAA:1; CREW:6"),
  ("AI Tools & Platforms Landscape",
   "A tour of AI platforms and toolkits.",
   ["Tools of the trade", "GenAI tools and platforms", "AI toolkits for skill building"],
   "GB:a2,b4,c7"),
  ("AI Careers & Portfolio",
   "Positioning yourself for AI roles.",
   ["AI skills for career advancement", "Portfolio projects and career launch", "Project-based learning and community engagement"],
   "RB:7; GB:a5,b7,c8,c9"),
  ("Future Trends in AI",
   "Where the field is heading.",
   ["Agent ecosystems and self-healing systems", "Future of multi-agent AI and MCP", "Advanced topics and trends"],
   "BP:12; AAE:24; CREW:10; ARM:10; GB:a8,b8,c10; MAS:9"),
 ]),

dict(id="m17", title="Capstone Projects", level="Advanced", hours=20,
 goal="Integrate the course by building and shipping a production-grade AI system end to end, with evaluation and observability.",
 lab="Choose one capstone below. Deliverables: architecture doc, working repo, eval report with judge validation, deployment, monitoring dashboard and a demo.",
 topics=[
  ("Capstone A — Mortgage Guidelines Q&A Agentic RAG System",
   "An agent that answers loan officers' questions over mortgage underwriting guidelines, with citations, re-ranking and evaluation.",
   ["Agentic RAG with LangGraph", "Retrieval and faithfulness evals", "Deployment and monitoring"],
   "ARM:5; ARAG:10; LC:3"),
  ("Capstone B — Multi-Agent Auto-Loan Processing Assistant",
   "A crew of agents that checks an auto-loan application, verifies income and vehicle value, applies credit policy and writes a sourced decision memo for a human underwriter.",
   ["Planner / researcher / writer roles", "Tool use and MCP integration", "Multi-step trace evaluation"],
   "ARM:6; CREW:4; MAS:7"),
  ("Capstone C — Retirement-Planning Advisor Copilot",
   "An advisor copilot that pulls client portfolio and plan data through MCP, answers planning questions, and stays within suitability and compliance guardrails.",
   ["MCP servers for enterprise tools", "Auth, guardrails and approvals", "Knowledge-management GenAI architecture"],
   "ARM:7; AAS:7; MCP:12"),
  ("Capstone D — Credit-Card Fraud Alert Analyst",
   "Extend Module [[M:dbxsf]]'s fraud-alert analyst: add an agent that drafts cardholder outreach and chargeback paperwork, then package it for your portfolio.",
   ["Real-world applications and case studies", "Portfolio projects", "Deployment to production"],
   "CCM:9; ARAG:10; RB:7; BP:8"),
 ]),
]

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from module_dbx_snowflake import MODULE as DBX_SF_MODULE
MODULES.insert([m["id"] for m in MODULES].index("mlops") + 1, DBX_SF_MODULE)
from module_rag_search import MODULE as RAG_SEARCH_MODULE
MODULES.insert([m["id"] for m in MODULES].index("m6") + 1, RAG_SEARCH_MODULE)
from module_python_pyspark import MODULE as PYSPARK_MODULE
MODULES.insert(0, PYSPARK_MODULE)

ACCENTS = ["blue","purple","green","yellow","red"]

# ---------------------------------------------------------------- BUILD
def e(s): return html.escape(s, quote=True)

book_usage = defaultdict(set)   # bn -> set(module idx)
chap_usage = defaultdict(set)   # (bn, chapter title) used
n_topics = 0
for mi, m in enumerate(MODULES, 1):
    for t in m["topics"]:
        n_topics += 1
        for bn, items in parse_refs(t[3]):
            if isinstance(bn, str): continue   # General source, not a book
            book_usage[bn].add(mi)
            for lab, title in items:
                chap_usage[bn].add(title)

total_hours = sum(m["hours"] for m in MODULES)

GENERAL_NOTES = {
 "GENERAL": ("Course-authored reference architecture", "Not sourced from a book &mdash; patterns from Databricks, Snowflake and Azure OpenAI production practice."),
 "GENERAL-RAGDP": ("Course-authored RAG design patterns", "Not sourced from a book &mdash; patterns from FAISS, Azure AI Search / Foundry IQ, Elasticsearch and Google Vertex AI Search documentation and production practice. For RAG theory, see Module [[M:m6]]&rsquo;s book chapters."),
 "GENERAL-PYSPARK": ("Course-authored Python &amp; PySpark fundamentals", "Not sourced from a book &mdash; patterns from Python packaging, Apache Spark and Databricks (wheels, Asset Bundles, job clusters) documentation and production practice."),
}

def src_html(spec):
    rows = []
    for bn, items in parse_refs(spec):
        chs = " &middot; ".join(f'<span class="ch-ref"><strong>{e(l)}</strong> {e(tt)}</span>' for l, tt in items)
        if isinstance(bn, str) and bn.startswith("GENERAL"):
            gt, gd = GENERAL_NOTES[bn]
            rows.append(f'<li class="gen"><span class="book-num gen-num">GENERAL</span><strong>{gt}</strong>'
                        f'<div class="ch-list">{gd}</div></li>')
            continue
        if isinstance(bn, str):
            f, dtitle, _ = GEN_DOCS[bn[4:]]
            rows.append(
              f'<li class="gen"><a class="book-ref" href="{f if f.startswith(".") else GEN_LINK.format(f=f)}" target="_blank" rel="noopener">'
              f'<span class="book-num gen-num">GENERAL</span>{e(dtitle)}</a>'
              f'<div class="ch-list">{chs}</div></li>')
            continue
        b = books[bn-1]
        rows.append(
          f'<li><a class="book-ref" href="{BOOK_LINK.format(n=bn)}" target="_blank" rel="noopener">'
          f'<span class="book-num">B{bn}</span>{e(clean(b["title"]))}</a>'
          f' <span class="book-author">&mdash; {e(clean(b["authors"]))}</span>'
          f'<div class="ch-list">{chs}</div></li>')
    return '<ul class="src-list">' + "".join(rows) + "</ul>"

toc_items = [f'<div class="toc-item"><span class="toc-num">{i}</span><a href="#{m["id"]}">{e(m["title"])}</a></div>'
             for i, m in enumerate(MODULES, 1)]
half = (len(toc_items) + 1) // 2
toc_items = ['<div class="toc-item"><span class="toc-num">&#9733;</span><a href="#audience">Who This Course Is For</a></div>', '<div class="toc-item"><span class="toc-num">FS</span><a href="#fs">Financial Services Focus</a></div>'] + toc_items
half = (len(toc_items) + 1) // 2
toc_items_r = toc_items[half:] + ['<div class="toc-item"><span class="toc-num">A</span><a href="#books">Appendix &mdash; Source Book Index</a></div>']

sections = []
for mi, m in enumerate(MODULES, 1):
    topics_html = []
    for ti, tp in enumerate(m["topics"], 1):
        title, summary, points, spec = tp[:4]
        extra = tp[4] if len(tp) > 4 else ""
        pts = "".join(f"<li>{e(p)}</li>" for p in points)
        topics_html.append(f'''
    <div class="step-box topic" data-search="{e((title+' '+summary+' '+' '.join(points)).lower())}">
      <div class="step-bar">{mi}.{ti} <span class="step-title">&mdash; {e(title)}</span></div>
      <div class="step-body">
        <p>{e(summary)}</p>
        <div class="row g-3">
          <div class="col-lg-5">
            <div class="mini-head">What you will learn</div>
            <ul class="mb-0">{pts}</ul>
          </div>
          <div class="col-lg-7">
            <div class="mini-head">{"Source &mdash; General" if spec.startswith("GENERAL") else "Source &mdash; General (MLOps playbooks)" if spec.startswith("GEN-") else "Source books &amp; chapters"}</div>
            {src_html(spec)}
          </div>
        </div>
        {('<div class="mt-3">' + extra + '</div>') if extra else ''}
      </div>
    </div>''')
    sections.append(f'''
  <section id="{m["id"]}" class="mb-5 module">
    <h2 class="section-title"><span class="toc-num">{mi}</span>Module {mi} &mdash; {e(m["title"])}</h2>
    <div class="row g-3 mb-4">
      <div class="col-md-8"><div class="card shadow-sm accent-blue h-100"><div class="card-body">
        <div class="mini-head">Module goal</div><p class="mb-0">{e(m["goal"])}</p></div></div></div>
      <div class="col-md-4"><div class="card shadow-sm accent-yellow h-100"><div class="card-body">
        <div class="mini-head">At a glance</div>
        <div class="small"><strong>Level:</strong> {e(m["level"])}<br><strong>Est. time:</strong> {m["hours"]} hours<br><strong>Topics:</strong> {len(m["topics"])}<br><strong>{"Books cited:</strong> " + str(nb) if (nb := len({bn for t in m["topics"] for bn,_ in parse_refs(t[3]) if isinstance(bn, int)})) else "Source:</strong> General"}</div>
      </div></div></div>
    </div>
    {''.join(topics_html)}
    <div class="card shadow-sm accent-green mb-2"><div class="card-body py-3">
      <div class="mini-head">Hands-on lab</div><p class="mb-0">{e(m["lab"])}</p></div></div>
    <p class="back-to-top mt-2"><a href="#toc">&uarr; Back to Table of Contents</a></p>
  </section>''')

book_rows = []
for bn, b in enumerate(books, 1):
    mods = sorted(book_usage.get(bn, []))
    links = " ".join(f'<a class="badge badge-tool text-decoration-none" href="#{MODULES[i-1]["id"]}">M{i}</a>' for i in mods)
    nch = len([c for c in b["chapters"] if c["number"]])
    book_rows.append(f'<tr><td class="text-center"><strong>B{bn}</strong></td><td><a href="{BOOK_LINK.format(n=bn)}" target="_blank" rel="noopener">{e(clean(b["title"]))}</a><div class="small text-muted">{e(clean(b.get("subtitle","") or ""))}</div></td><td>{e(clean(b["authors"]))}</td><td>{len(chap_usage[bn])}/{nch}</td><td>{links}</td></tr>')


# ---------------------------------------------------------------- FINANCIAL SERVICES FOCUS
_num = {m["id"]: i for i, m in enumerate(MODULES, 1)}
def _ml(mid, text): return f'<li><a href="#{mid}" class="badge badge-tool text-decoration-none me-1">M{_num[mid]}</a>{text}</li>'
def _badges(ms): return " ".join(f'<a class="badge badge-tool text-decoration-none" href="#{m}">M{_num[m]}</a>' for m in ms)
FS_DOMAINS = [
 ("Credit Cards", "var(--biz-blue)", "Fraud, disputes, servicing and complaints", [
   ("m1", "Credit-card default prediction (lab)"), ("m2", "Transaction-sequence model for unusual spending (lab)"),
   ("m3", "ML system design for a card-fraud model (lab)"), ("mlops", "Champion vs challenger: dispute-reason classifier"),
   ("dbxsf", "Fraud-alert analyst: Snowflake + RAG + GPT, batch and online"), ("m4", "Complaint routing classifier (lab)"),
   ("m8", "On-brand card marketing visuals (lab)"), ("m11", "Card-servicing MCP server (lab)"), ("m17", "Capstone D: fraud alert analyst")]),
 ("Mortgage Processing", "var(--biz-purple)", "Documents, underwriting and loan-file review", [
   ("m2", "Classifying scanned loan documents (lab)"), ("m6", "Underwriting-guidelines RAG app (lab)"),
   ("m10", "Multi-agent loan-file review crew (lab)"), ("m12", "Amortization feature built with Claude Code (lab)"),
   ("m13", "Error analysis and LLM-judge on RAG traces (lab)"), ("m17", "Capstone A: mortgage guidelines Q&amp;A")]),
 ("Auto Loans", "var(--biz-green)", "Applications, decisioning and fair lending", [
   ("m1", "Auto-loan delinquency prediction (lab)"), ("m5", "Field extraction from loan applications (lab)"),
   ("m9", "Loan-processing agent with human approval (lab)"), ("m13", "Evaluating agent traces (lab)"),
   ("m15", "Threat model and fair-lending check (lab)"), ("m17", "Capstone B: auto-loan processing assistant")]),
 ("Retirement Planning", "var(--biz-yellow)", "Advice, suitability and advisor productivity", [
   ("mlops", "AutoML retirement-product recommender with guardrails"), ("m7", "Fine-tuning on retirement-planning Q&amp;A (lab)"),
   ("m16", "Advisor-copilot product brief (lab)"), ("m17", "Capstone C: retirement-planning advisor copilot")]),
]
FS_REG = [
 ("Model risk management", "Versioned, validated, approved models; champion/challenger audit trail", ["mlops", "dbxsf"]),
 ("PCI DSS &amp; card data", "Tokenized card numbers; nothing sensitive in LLM prompts or logs", ["dbxsf"]),
 ("Regulation Z disputes", "Billing-error timelines that make correct dispute routing matter", ["mlops"]),
 ("Fair lending &amp; bias", "Checking credit recommendations across applicant groups", ["m15"]),
 ("Explainability", "Similar-case evidence and cited procedures behind every prediction", ["mlops", "dbxsf"]),
 ("Suitability &amp; advice", "Guardrails for regulated retirement and investment advice", ["mlops", "m17"]),
 ("Human in the loop", "AI recommends; analysts, underwriters and advisors decide", ["dbxsf", "m9", "m15"]),
 ("Security &amp; privacy", "Least privilege, private networking, PII minimization, guardrails", ["dbxsf", "m15"]),
]
fs_cards = "".join(
  f'<div class="col-md-6 col-xl-3"><div class="card shadow-sm h-100" style="border-top:5px solid {c};">'
  f'<div class="card-body"><h3 class="h6 fw-bold mb-1">{t}</h3><div class="small text-muted mb-2">{sub}</div>'
  f'<ul class="list-unstyled small mb-0 fs-list">{"".join(_ml(mid, x) for mid, x in items)}</ul></div></div></div>'
  for t, c, sub, items in FS_DOMAINS)
fs_reg_rows = "".join(f'<tr><td><strong>{t}</strong></td><td>{d}</td><td>{_badges(ms)}</td></tr>' for t, d, ms in FS_REG)
fs_section = f"""
  <section id="fs" class="mb-5">
    <h2 class="section-title"><span class="toc-num">FS</span>Financial Services Focus</h2>
    <div class="card shadow-sm accent-blue mb-4"><div class="card-body">
      <p class="mb-0">This course teaches general AI engineering, but every hands-on lab, worked example and capstone is set in <strong>financial services</strong>: <strong>credit cards</strong>, <strong>mortgage processing</strong>, <strong>auto loans</strong> and <strong>retirement planning</strong>. Learners practise on the problems banks and card issuers actually face, under the regulatory constraints they actually work with. Click a module badge to jump to it.</p>
    </div></div>
    <div class="row g-3 mb-4">{fs_cards}</div>
    <div class="mini-head">Regulatory &amp; risk themes covered</div>
    <div class="table-responsive">
      <table class="table table-bordered table-striped lib-table bg-white mb-0">
        <thead><tr><th>Theme</th><th>What learners practise</th><th>Where</th></tr></thead>
        <tbody>{fs_reg_rows}</tbody>
      </table>
    </div>
    <p class="back-to-top mt-2"><a href="#toc">&uarr; Back to Table of Contents</a></p>
  </section>
"""


# ---------------------------------------------------------------- AUDIENCE: WHO THIS COURSE IS FOR
AUD_ROLES = [
 ("&#128187;", "Software Developers", "Build with coding agents, LLM APIs, RAG and MCP; give agents the right context", ["pyspark", "m12", "m5", "m9", "m11"]),
 ("&#128452;", "Data Engineers", "Feed AI with governed data: pipelines, document search indexes, Databricks and Snowflake", ["pyspark", "m3", "dbxsf", "ragsearch", "m14"]),
 ("&#128202;", "Business Analysts", "Find high-value AI use cases, map workflows for agents, read AI error analysis", ["m16", "m9", "m5", "m13"]),
 ("&#128203;", "Project Managers", "Plan, cost and govern AI initiatives; manage AI delivery risk", ["m16", "m14", "m15"]),
 ("&#9989;", "QA Professionals", "Test non-deterministic systems: evals, LLM-as-judge, guardrails, red-teaming", ["m13", "m12", "m15"]),
 ("&#128260;", "Scrum Masters", "Run delivery teams where humans and agents share the backlog", ["m12", "m16", "m10"]),
 ("&#127919;", "Product Owners", "Define agentic products, success metrics and human-in-the-loop experiences", ["m16", "m9", "m13"]),
 ("&#127959;", "Solution Architects", "Design agentic platforms: orchestration, protocols, LLMOps, security", ["m14", "m10", "m11", "m15"]),
]
aud_roles = "".join(
  f'<div class="col-sm-6 col-lg-3"><div class="card shadow-sm h-100 role-card"><div class="card-body">'
  f'<div class="role-icon">{ic}</div><h3 class="h6 fw-bold mb-1">{t}</h3><p class="small text-muted mb-2">{d}</p>'
  f'<div>{_badges(ms)}</div></div></div></div>'
  for ic, t, d, ms in AUD_ROLES)

aud_section = f"""
  <section id="audience" class="mb-5">
    <h2 class="section-title"><span class="toc-num">&#9733;</span>Who This Course Is For</h2>
    <div class="card shadow-sm accent-purple mb-4"><div class="card-body">
      <p class="mb-2">This course is for <strong>Enterprise IT professionals</strong> who work on large, complex IT initiatives today and want to build the AI skills their roles will need. That includes software developers, data engineers, business analysts, project managers, QA professionals, Scrum masters, product owners and architects.</p>
      <p class="mb-0">Enterprises are adopting AI in <strong>two major ways</strong>. The course prepares you for both:</p>
    </div></div>

    <div class="row g-4 mb-4">
      <div class="col-lg-6">
        <div class="step-box h-100 mb-0">
          <div class="step-bar">#1 <span class="step-title">&mdash; Agentic AI-driven software delivery</span></div>
          <div class="step-body">
            <p>Coding agents increasingly write, test and review software alongside the team. The human job shifts from typing code to making sure <strong>the agents get the right context</strong>, the result is <strong>quality software</strong>, and it is delivered at the <strong>most optimal cost</strong>.</p>
            <table class="table table-bordered lib-table bg-white mb-2">
              <thead><tr><th>Focus</th><th>What you learn</th><th>Modules</th></tr></thead>
              <tbody>
                <tr><td><strong>Right context</strong></td><td>Context engineering, specs and project memory, RAG over codebases and docs, MCP connections to enterprise systems</td><td>{_badges(["m5", "m6", "ragsearch", "m11", "m12"])}</td></tr>
                <tr><td><strong>Quality software</strong></td><td>Agent-written tests, AI code review, evals and LLM-as-judge in CI, guardrails</td><td>{_badges(["m12", "m13", "m15"])}</td></tr>
                <tr><td><strong>Optimal cost</strong></td><td>Model selection, small models, prompt caching, token budgets, multi-agent orchestration</td><td>{_badges(["m4", "m7", "m10", "m14"])}</td></tr>
              </tbody>
            </table>
            <p class="small text-muted mb-0">Every role takes part: BAs and product owners write the specs agents work from, QA defines the evals, Scrum masters and PMs run teams where people and agents share the work.</p>
          </div>
        </div>
      </div>
      <div class="col-lg-6">
        <div class="step-box h-100 mb-0">
          <div class="step-bar">#2 <span class="step-title">&mdash; Agentic AI to automate business workflows</span></div>
          <div class="step-body">
            <p><strong>Example:</strong> a loan officer spends about <strong>3 hours</strong> entering data for a complex loan application. With an agentic AI workflow assisting them, the same application takes about <strong>15 minutes</strong>. The officer reviews and decides; the agents do the reading, re-keying and checking. As an IT professional, you learn to design, build and run workflows like this for the business.</p>
            <table class="table table-bordered lib-table bg-white mb-2">
              <thead><tr><th>Today (~3 hours)</th><th>With agentic AI (~15 minutes)</th></tr></thead>
              <tbody>
                <tr><td>Gather and read pay stubs, W-2s, bank statements and ID &mdash; ~45 min</td><td>Agents classify the documents and extract every field, with the source highlighted {_badges(["m2", "m5"])}</td></tr>
                <tr><td>Re-key hundreds of fields into the loan origination system &mdash; ~90 min</td><td>Agent pre-fills the loan origination system through tools / MCP {_badges(["m9", "m11"])}</td></tr>
                <tr><td>Cross-check income, debt-to-income and credit policy &mdash; ~30 min</td><td>Agents check the numbers against underwriting guidelines and flag exceptions {_badges(["m6", "m10"])}</td></tr>
                <tr><td>Write notes and conditions &mdash; ~15 min</td><td>Officer reviews the pre-filled file, resolves flagged exceptions and approves &mdash; <strong>~15 min</strong> {_badges(["m13", "m15"])}</td></tr>
              </tbody>
            </table>
            <p class="small text-muted mb-0">Timings are illustrative. The human stays the decision-maker: fair-lending checks, audit trails and approval steps are part of the design (Module {_num["m15"]}). Capstone B builds this end to end.</p>
          </div>
        </div>
      </div>
    </div>
    <div class="mini-head">Roles this course is designed for</div>
    <div class="row g-3 mb-2">{aud_roles}</div>

    <p class="back-to-top mt-2"><a href="#toc">&uarr; Back to Table of Contents</a></p>
  </section>
"""

course_map = """  PHASE 1 · FOUNDATIONS & MLOPS     PHASE 2 · GENERATIVE AI           PHASE 3 · AGENTIC AI              PHASE 4 · PRODUCTION
 ┌─────────────────────────────┐   ┌───────────────────────────┐   ┌──────────────────────────────┐   ┌───────────────────────────────┐
 │ M1  Python & PySpark        │   │ M7  LLMs & Transformers   │   │ M13 AI Agents: Foundations   │   │ M17 Evaluating AI Systems     │
 │ M2  AI & ML Foundations     │──►│ M8  Prompt & Context Eng. │──►│ M14 Multi-Agent Systems      │──►│ M18 Architecture & LLMOps     │
 │ M3  Deep Learning           │   │ M9  RAG                   │   │ M15 Model Context Protocol   │   │ M19 Responsible AI & Security │
 │ M4  ML Systems & MLOps      │   │ M10 RAG Design Patterns   │   │ M16 AI-Assisted Dev (Claude  │   │ M20 Strategy, Teams, Careers  │
 │ M5  MLOps in Practice       │   │ M11 Fine-Tuning & Data    │   │     Code)                    │   │                               │
 │ M6  Databricks + Snowflake  │   │ M12 Generative Media      │   │                              │   │                               │
 └─────────────────────────────┘   └───────────────────────────┘   └──────────────────────────────┘   └───────────────┬───────────────┘
                                                                                                                      ▼
                                                                                                      M21  CAPSTONE PROJECT"""

page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI Training for Enterprise IT Professionals</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/highlight.js@11.9.0/styles/vs2015.min.css">
<style>
  :root{{
    --biz-blue:#0d6efd; --biz-blue-light:#6ea8fe; --biz-blue-dark:#084298;
    --biz-yellow:#ffc107; --biz-red:#dc3545; --biz-green:#198754; --biz-purple:#6f42c1;
    --nav-blue:#04264d; --nav-yellow:#ffd60a; --azure:#0078d4;
  }}
  body{{ background:#f7f8fa; margin:0; }}
  .topnav{{ position:sticky; top:0; z-index:1030; background:var(--nav-blue); color:var(--nav-yellow);
    padding:.9rem 1.5rem; display:flex; justify-content:space-between; align-items:center;
    box-shadow:0 .15rem .5rem rgba(0,0,0,.25); }}
  .topnav .brand{{ display:inline-flex; align-items:center; text-decoration:none; }}
  .topnav .brand-logo{{ height:44px; width:auto; display:block; }}
  .topnav .tagline{{ font-weight:600; font-size:1.05rem; color:var(--nav-yellow); letter-spacing:.15em; word-spacing:.6em; font-style:italic; }}
  @media (max-width:576px){{ .topnav{{ flex-direction:column; text-align:center; gap:.4rem; padding:.75rem 1rem; }} }}
  section[id]{{ scroll-margin-top:84px; }}
  html{{ scroll-behavior:smooth; }}
  .hero{{ background:linear-gradient(120deg, #04264d 0%, #0d6efd 55%, #0078d4 100%); color:#fff; }}
  .hero .stat{{ background:rgba(255,255,255,.12); border-radius:.5rem; padding:.75rem 1rem; text-align:center; }}
  .hero .stat .v{{ font-size:1.6rem; font-weight:700; color:var(--nav-yellow); line-height:1.1; }}
  .hero .stat .l{{ font-size:.8rem; opacity:.9; }}
  .accent-blue{{ border-left:5px solid var(--biz-blue); }}
  .accent-green{{ border-left:5px solid var(--biz-green); }}
  .accent-red{{ border-left:5px solid var(--biz-red); }}
  .accent-yellow{{ border-left:5px solid var(--biz-yellow); }}
  .accent-purple{{ border-left:5px solid var(--biz-purple); }}
  .section-title{{ display:inline-flex; align-items:center; gap:.6rem; padding-bottom:.4rem; border-bottom:3px solid var(--azure); margin-bottom:1.25rem; }}
  .toc-num{{ display:inline-flex; align-items:center; justify-content:center; width:1.8rem; height:1.8rem; border-radius:50%;
    background:var(--biz-yellow); color:#2b2b2b; font-weight:700; font-size:.85rem; margin-right:.5rem; flex:none; }}
  .section-title .toc-num{{ width:2.2rem; height:2.2rem; font-size:1rem; margin-right:0; }}
  .toc-list a{{ text-decoration:none; color:#212529; }}
  .toc-list a:hover{{ color:var(--azure); text-decoration:underline; }}
  .toc-item{{ display:flex; align-items:center; padding:.4rem 0; }}
  .back-to-top{{ font-size:.85rem; }}
  .color-key-dot{{ width:.9rem; height:.9rem; border-radius:50%; display:inline-block; margin-right:.4rem; }}
  table thead th{{ background:#eef3fb; }}
  .badge-tool{{ background:#04264d; color:var(--nav-yellow); }}
  .badge-tool:hover{{ background:var(--azure); color:#fff; }}
  .step-box{{ background:#e9ecef; border-radius:.5rem; overflow:hidden; margin:0 0 1.25rem; box-shadow:0 .15rem .5rem rgba(0,0,0,.12); }}
  .step-box .step-bar{{ background:var(--nav-blue); color:#5BF527; font-weight:700; padding:.5rem 1.1rem; font-size:.95rem; letter-spacing:.02em; }}
  .step-box .step-bar .step-title{{ font-weight:700; }}
  .step-box .step-body{{ padding:1rem 1.25rem; }}
  .mini-head{{ font-size:.75rem; font-weight:700; text-transform:uppercase; letter-spacing:.08em; color:var(--biz-blue-dark); margin-bottom:.35rem; }}
  .src-list{{ list-style:none; padding-left:0; margin:0; }}
  .src-list li{{ background:#fff; border-left:4px solid var(--biz-purple); border-radius:.35rem; padding:.45rem .7rem; margin-bottom:.45rem; font-size:.88rem; }}
  .src-list li:last-child{{ margin-bottom:0; }}
  .src-list li.gen{{ border-left-color:var(--azure); }}
  .book-num.gen-num{{ background:var(--azure); color:#fff; letter-spacing:.05em; }}
  .book-ref{{ font-weight:600; color:var(--nav-blue); text-decoration:none; }}
  .book-ref:hover{{ color:var(--azure); text-decoration:underline; }}
  .book-num{{ display:inline-block; background:var(--nav-blue); color:var(--nav-yellow); font-size:.7rem; font-weight:700; border-radius:.25rem; padding:.05rem .35rem; margin-right:.4rem; vertical-align:1px; }}
  .book-author{{ color:#6c757d; font-style:italic; }}
  .ch-list{{ margin-top:.2rem; color:#343a40; font-size:.82rem; }}
  .ch-ref strong{{ color:var(--biz-purple); }}
  .diagram-pre{{ background:#04264d; color:#e6edf3; border-radius:.5rem; padding:1.1rem 1.25rem; overflow-x:auto; font-family:'Fira Code',Consolas,Monaco,monospace; font-size:.78rem; line-height:1.5; box-shadow:0 .15rem .5rem rgba(0,0,0,.25); }}
  .lib-table{{ font-size:.85rem; }}
  .lib-table td, .lib-table th{{ vertical-align:top; }}
  .search-box{{ max-width:420px; }}
  .fs-pill{{ background:rgba(255,255,255,.15); color:#fff; border:1px solid rgba(255,255,255,.45); font-size:.85rem; font-weight:600; padding:.45rem .8rem; }}
  .fs-pill:hover{{ background:var(--nav-yellow); color:#04264d; }}
  .fs-list li{{ padding:.2rem 0; }}
  .role-card{{ border-top:4px solid var(--azure); }}
  .role-icon{{ font-size:1.6rem; line-height:1; margin-bottom:.4rem; }}
  .step-box.h-100{{ display:flex; flex-direction:column; }}
  .code-window{{ background:#084298; border-radius:.5rem; overflow:hidden; margin:.5rem 0 1.25rem; box-shadow:0 .25rem .75rem rgba(0,0,0,.3); }}
  .code-window .code-titlebar{{ background:#323233; color:#cccccc; padding:.45rem .9rem; font-size:.8rem; display:flex; align-items:center; gap:.4rem; font-family:'Segoe UI',Roboto,sans-serif; }}
  .code-window .dot{{ width:.7rem; height:.7rem; border-radius:50%; display:inline-block; }}
  .dot-red{{ background:#ff5f56; }} .dot-yellow{{ background:#ffbd2e; }} .dot-green{{ background:#27c93f; }}
  .code-window .code-filename{{ margin-left:.5rem; opacity:.85; }}
  .code-window pre{{ margin:0 !important; padding:1rem 1.25rem !important; background:#084298 !important; overflow-x:auto; }}
  .code-window code, .code-window code *{{ font-family:'Fira Code',Consolas,Monaco,monospace; font-size:.8rem; background:transparent !important; color:#ffffff !important; font-weight:700 !important; text-shadow:none; }}
  .step-body .diagram-pre{{ margin-bottom:1rem; }}
  .checklist{{ list-style:none; padding-left:0; }}
  .checklist li{{ padding:.15rem 0 .15rem 1.7rem; position:relative; }}
  .checklist li::before{{ content:"±0"; position:absolute; left:0; top:0; font-size:1.1rem; color:var(--azure); line-height:1.4; }}
  .hidden{{ display:none !important; }}
  footer{{ background:var(--nav-blue); }}
  footer a{{ color:#fff; }}
</style>
</head>
<body>

<div class="topnav">
  <span class="brand"><img class="brand-logo" src="logo.svg" alt="RAG Champ"></span>
  <div class="tagline">AI TRAINING COURSE</div>
</div>

<header class="hero py-5">
  <div class="container">
    <div class="row align-items-center g-4">
      <div class="col-lg-8">
        <span class="badge rounded-pill bg-warning text-dark mb-3">Financial Services &middot; Course Material &middot; Curriculum &amp; Syllabus</span>
        <h1 class="display-6 fw-bold">AI Training for Enterprise IT Professionals</h1>
        <p class="h5 fw-normal mb-3" style="color:var(--nav-yellow);">A comprehensive training course for Enterprise IT professionals who want to learn AI. This course refers to financial services use cases for the business domains of banks, credit card issuers and wealth management.</p>
        <p class="lead mb-3">A complete curriculum from <strong>Python &amp; PySpark</strong> and <strong>machine-learning fundamentals</strong> to <strong>LLMs, RAG, fine-tuning, AI agents, multi-agent systems, MCP</strong>, <strong>evaluation</strong> and <strong>production LLMOps</strong>. Topics were consolidated and de-duplicated from the tables of contents of <strong>{len(books)} reference books</strong>; every topic lists the <strong>book, author and chapters</strong> where you can study it in depth. Hands-on MLOps topics come from internal playbooks and are marked <strong>General</strong>. Every lab, worked example and capstone uses a <strong>financial-services</strong> problem and its regulatory constraints.</p>
        <div class="d-flex flex-wrap gap-2">
          <a href="#fs" class="badge rounded-pill text-decoration-none fs-pill">&#128179; Credit Cards</a>
          <a href="#fs" class="badge rounded-pill text-decoration-none fs-pill">&#127968; Mortgage Processing</a>
          <a href="#fs" class="badge rounded-pill text-decoration-none fs-pill">&#128663; Auto Loans</a>
          <a href="#fs" class="badge rounded-pill text-decoration-none fs-pill">&#127974; Retirement Planning</a>
        </div>
      </div>
      <div class="col-lg-4">
        <div class="row g-2">
          <div class="col-6"><div class="stat"><div class="v">{len(MODULES)}</div><div class="l">Modules</div></div></div>
          <div class="col-6"><div class="stat"><div class="v">{n_topics}</div><div class="l">Unique topics</div></div></div>
          <div class="col-6"><div class="stat"><div class="v">{len(books)}</div><div class="l">Source books</div></div></div>
          <div class="col-6"><div class="stat"><div class="v">~{total_hours}h</div><div class="l">Est. learning time</div></div></div>
        </div>
      </div>
    </div>
  </div>
</header>

<main class="container my-5">

  <div class="mb-5">
    <div class="card border-0 shadow-sm"><div class="card-body py-3">
      <div class="row g-2 small text-center text-md-start">
        <div class="col-6 col-md-3"><span class="color-key-dot" style="background:var(--biz-blue);"></span>Blue &mdash; module goal</div>
        <div class="col-6 col-md-3"><span class="color-key-dot" style="background:var(--biz-yellow);"></span>Yellow &mdash; level, time &amp; scope</div>
        <div class="col-6 col-md-3"><span class="color-key-dot" style="background:var(--biz-purple);"></span>Purple &mdash; source book &amp; chapters <span class="text-nowrap">(<span class="color-key-dot" style="background:var(--azure);margin-right:.2rem;"></span>Azure &mdash; General)</span></div>
        <div class="col-6 col-md-3"><span class="color-key-dot" style="background:var(--biz-green);"></span>Green &mdash; hands-on lab</div>
      </div>
    </div></div>
  </div>

  <section id="toc" class="mb-5">
    <h2 class="section-title">Table of Contents</h2>
    <div class="card shadow-sm"><div class="card-body">
      <div class="row toc-list">
        <div class="col-md-6">{''.join(toc_items[:half])}</div>
        <div class="col-md-6">{''.join(toc_items_r)}</div>
      </div>
    </div></div>
  </section>

{aud_section}
{fs_section}
  <section id="map" class="mb-5">
    <h2 class="section-title">Course Map &mdash; Four Phases</h2>
    <div class="card shadow-sm accent-purple mb-4"><div class="card-body">
      <p class="mb-0">The course moves from <strong>foundations</strong> (how models learn) to <strong>generative AI</strong> (using and adapting LLMs), to <strong>agentic AI</strong> (systems that plan and act), and finally to <strong>production</strong> (evaluating, operating, securing and governing them). Each module ends with a <strong>hands-on lab</strong>; the course closes with a <strong>capstone</strong>. Click any book link to open its full table of contents in the <a href="../AI-BOOKS/AI-BOOKS.html" target="_blank" rel="noopener">AI Books library</a>.</p>
    </div></div>
    <pre class="diagram-pre">{course_map}</pre>
    <div class="d-flex flex-wrap align-items-center gap-2 mt-3">
      <input id="q" type="search" class="form-control search-box" placeholder="Filter topics (e.g. LoRA, MCP, drift, judge)…">
      <span id="qcount" class="small text-muted"></span>
    </div>
  </section>
{''.join(sections)}

  <section id="books" class="mb-5">
    <h2 class="section-title"><span class="toc-num">A</span>Appendix &mdash; Source Book Index</h2>
    <div class="card shadow-sm accent-purple mb-3"><div class="card-body py-3">
      <p class="mb-0 small">All {len(books)} books from the AI Books library, with the number of their chapters cited in this course and the modules that draw on them. Book numbers (<strong>B1&ndash;B{len(books)}</strong>) match the library page.</p>
    </div></div>
    <div class="table-responsive">
      <table class="table table-bordered table-striped lib-table bg-white">
        <thead><tr><th>#</th><th>Book</th><th>Author(s)</th><th>Chapters cited</th><th>Used in modules</th></tr></thead>
        <tbody>{''.join(book_rows)}</tbody>
      </table>
    </div>
    <p class="back-to-top mt-2"><a href="#toc">&uarr; Back to Table of Contents</a></p>
  </section>

</main>

<footer class="text-white py-4 mt-5">
  <div class="container text-center small">
    AI Training for Enterprise IT Professionals &mdash; curriculum consolidated from the tables of contents of {len(books)} books in the <a href="../AI-BOOKS/AI-BOOKS.html">AI Books library</a>. Time estimates are guidance for self-paced study.
  </div>
</footer>

<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/highlight.js@11.9.0/build/highlight.min.js"></script>
<script>hljs.highlightAll();</script>
<script>
(function(){{
  var q=document.getElementById('q'), cnt=document.getElementById('qcount');
  var topics=[].slice.call(document.querySelectorAll('.topic'));
  var mods=[].slice.call(document.querySelectorAll('section.module'));
  q.addEventListener('input',function(){{
    var v=q.value.trim().toLowerCase(), n=0;
    topics.forEach(function(t){{ var hit=!v||t.dataset.search.indexOf(v)>-1||t.textContent.toLowerCase().indexOf(v)>-1; t.classList.toggle('hidden',!hit); if(hit)n++; }});
    mods.forEach(function(m){{ m.classList.toggle('hidden', v && !m.querySelector('.topic:not(.hidden)')); }});
    cnt.textContent = v ? n+' matching topic'+(n===1?'':'s') : '';
  }});
}})();
</script>
</body>
</html>
'''

page = re.sub(r"\[\[M:(\w+)\]\]", lambda mm: str(_num[mm.group(1)]), page)
assert "[[M:" not in page
open(OUT, "w", encoding="utf-8").write(page)
print("modules", len(MODULES), "topics", n_topics, "hours", total_hours)
for bn, b in enumerate(books, 1):
    allch = [clean(TITLE_FIX.get((bn,c["number"]), c["title"])) for c in b["chapters"] if c["number"] and c["sections"]]
    miss = [t for t in allch if t not in chap_usage[bn]]
    if miss: print(f"B{bn} uncited:", miss)
