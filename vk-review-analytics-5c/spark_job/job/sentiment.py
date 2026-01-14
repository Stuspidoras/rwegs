import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

# IMPORTANT: order must match your fine-tuned model logits indices.
LABELS = ["very_negative", "negative", "neutral", "positive", "very_positive"]

def load_sentiment(model_dir: str):
    tok = AutoTokenizer.from_pretrained(model_dir)
    mdl = AutoModelForSequenceClassification.from_pretrained(model_dir)
    mdl.eval()
    return tok, mdl

@torch.no_grad()
def predict_sentiment(tokenizer, model, texts, max_length=192, batch_size=32):
    labels = []
    confs = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i+batch_size]
        enc = tokenizer(batch, padding=True, truncation=True, max_length=max_length, return_tensors="pt")
        logits = model(**enc).logits
        probs = torch.softmax(logits, dim=-1)
        conf, idx = torch.max(probs, dim=-1)

        idx = idx.cpu().tolist()
        conf = conf.cpu().tolist()

        labels.extend([LABELS[j] for j in idx])
        confs.extend([float(c) for c in conf])
    return labels, confs
