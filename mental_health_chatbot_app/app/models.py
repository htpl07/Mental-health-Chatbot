# app/models.py
# Loads the emotion model and sets up zero-shot pipeline

import os
import json
import torch
import torch.nn as nn
from transformers import AutoTokenizer, AutoConfig, AutoModel, pipeline
from .utils import DISTORTION_LABELS

EMO_MODEL_DIR = os.path.join(os.path.dirname(__file__), '..', 'emotion_detection_model')
EMO_STATE_PATH = os.path.join(EMO_MODEL_DIR, 'best_model.pt')
LABELS_PATH = os.path.join(EMO_MODEL_DIR, 'label_names.json')
BACKBONE = 'bert-base-uncased'  # change if you used different
DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

# Load labels
if os.path.exists(LABELS_PATH):
    with open(LABELS_PATH, 'r') as f:
        EMOTION_LABELS = json.load(f)
else:
    # fallback - 28 labels default for goemotions
    EMOTION_LABELS = [f'label_{i}' for i in range(28)]

NUM_EMOTIONS = len(EMOTION_LABELS)

class EmotionModel(nn.Module):
    def __init__(self, backbone_name, num_labels, dropout=0.1):
        super().__init__()
        self.config = AutoConfig.from_pretrained(backbone_name)
        self.encoder = AutoModel.from_pretrained(backbone_name)
        hidden = self.config.hidden_size
        self.dropout = nn.Dropout(dropout)
        self.classifier = nn.Linear(hidden, num_labels)

    def forward(self, input_ids, attention_mask):
        out = self.encoder(input_ids=input_ids, attention_mask=attention_mask)
        cls = out.last_hidden_state[:, 0, :]
        cls = self.dropout(cls)
        logits = self.classifier(cls)
        return logits

# these will be initialized at startup
tokenizer = None
emo_model = None
distortion_pipeline = None

def init_models():
    global tokenizer, emo_model, distortion_pipeline
    # tokenizer from saved folder
    tokenizer = AutoTokenizer.from_pretrained(EMO_MODEL_DIR)

    # build architecture and load weights
    emo_model = EmotionModel(BACKBONE, NUM_EMOTIONS)
    if os.path.exists(EMO_STATE_PATH):
        state = torch.load(EMO_STATE_PATH, map_location='cpu')
        try:
            emo_model.load_state_dict(state)
        except Exception:
            emo_model.load_state_dict(state, strict=False)
    else:
        raise FileNotFoundError('best_model.pt not found in emotion_detection_model')

    emo_model.to(DEVICE)
    emo_model.eval()

    device_name = 'mps' if torch.backends.mps.is_available() else 'cpu'
    # zero-shot
    distortion_pipeline = pipeline('zero-shot-classification', model='facebook/bart-large-mnli', device=device_name)

    return tokenizer, emo_model, distortion_pipeline

# helper prediction functions
import numpy as np
import torch.nn.functional as F

def predict_emotions(text, top_k=3, threshold=0.3):
    # returns list of (label, score)
    global tokenizer, emo_model
    toks = tokenizer(text, truncation=True, padding=True, return_tensors='pt', max_length=128).to(DEVICE)
    with torch.no_grad():
        logits = emo_model(toks['input_ids'], toks['attention_mask'])
        probs = torch.sigmoid(logits).squeeze(0).cpu().numpy()

    idx = np.argsort(probs)[::-1][:top_k]
    out = [(EMOTION_LABELS[i], float(probs[i])) for i in idx if probs[i] >= threshold]
    if not out:
        out = [(EMOTION_LABELS[i], float(probs[i])) for i in idx]
    return out

def predict_distortions(text, candidate_labels=None, multi_label=False, threshold=0.3):
    global distortion_pipeline
    if candidate_labels is None:
        candidate_labels = DISTORTION_LABELS
    res = distortion_pipeline(text, candidate_labels=candidate_labels, multi_label=multi_label)
    labels = res['labels']
    scores = res['scores']
    pairs = [(labels[i], float(scores[i])) for i in range(len(labels))]
    kept = [p for p in pairs if p[1] >= threshold]
    if kept:
        return kept
    return pairs[:2]
