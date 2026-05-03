import os
import re
import string
from datetime import datetime
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
import nltk
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
import numpy as np

nltk.download('stopwords', quiet=True)
nltk.download('punkt', quiet=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, 'templates'),
    static_folder=os.path.join(BASE_DIR, 'static'),
    static_url_path='/static',
)
CORS(app)

stemmer = PorterStemmer()
stop_words = set(stopwords.words('english'))
prediction_history = []

FAKE_SAMPLES = [
    "SHOCKING: Scientists PROVE vaccines cause autism in new study that mainstream media won't report!",
    "You won't BELIEVE what Obama did last night — this is TREASON and they're hiding it from you!",
    "BREAKING: Secret government documents reveal 5G towers are microchipping the population",
    "The TRUTH they don't want you to know: COVID was engineered in a lab to control us all",
    "Hollywood elites caught in massive underground network, FBI doing NOTHING about it",
    "URGENT: This common food you eat every day is SLOWLY KILLING YOU and doctors are paid to hide it",
    "EXPOSED: Soros funds thousands of paid protesters to DESTROY our democracy",
    "MIRACLE CURE: This one simple trick cures cancer overnight — Big Pharma is FURIOUS",
    "NASA admits moon landing was FAKE — astronaut confesses on deathbed",
    "Bill Gates plans to DEPOPULATE the world through climate change policies, leaked memo shows",
    "DEEP STATE revealed: Top CIA agents confess to rigging every election since 1980",
    "PROOF: The earth is actually flat and NASA has been lying to us for decades",
    "New World Order EXPOSED: UN troops set to invade America next month, military whistleblower says",
    "UNBELIEVABLE: This politician is secretly a lizard person — photos prove it",
    "The mainstream media REFUSES to cover this bombshell that will change everything you know",
    "THEY'RE POISONING YOUR WATER: Fluoride is a mind control chemical, scientist reveals truth",
    "ALERT: George Soros buying up all farmland to starve Americans into submission",
    "Chemtrails confirmed: Pilots speak out about secret spraying program over US cities",
    "LEAKED: Internal Pfizer documents prove vaccine has a kill switch activated by 5G signal",
    "BOMBSHELL REPORT: Supreme Court secretly abolished the constitution, nobody noticed",
    "Scientists SHOCKED as study reveals the earth will reverse its rotation in 2025",
    "Exclusive footage shows Bigfoot entering a government facility in Nevada",
    "MASSIVE COVER-UP: Thousands of children go missing every year and police are told to ignore it",
    "Donald Trump actually won the election by 50 million votes, hacker reveals rigged machines",
    "REVEALED: Every major bank is secretly owned by one family planning global takeover",
    "The government is hiding alien bodies in Area 51, former military personnel confirm",
    "DANGEROUS: New study shows wearing masks causes permanent brain damage from CO2",
    "Breaking: Top Democrat arrested for running a pizza shop pedophile ring",
    "EXPOSED: Biden administration secretly replacing US troops with Chinese soldiers",
    "SHOCK: Drinking bleach cures coronavirus, doctor who discovered this is now missing",
]

REAL_SAMPLES = [
    "Federal Reserve raises interest rates by 0.25 percentage points amid inflation concerns, analysts say",
    "New study published in Nature finds correlation between air pollution and increased respiratory disease rates",
    "Congress passes bipartisan infrastructure bill allocating $1.2 trillion over ten years for roads and bridges",
    "WHO recommends updated vaccine formulations to address new coronavirus variants this season",
    "Unemployment rate falls to 3.7 percent in October, Labor Department report shows",
    "Scientists at MIT develop new solar panel technology with 40 percent efficiency rate in laboratory tests",
    "Supreme Court rules 6-3 in landmark case affecting voting rights in three states",
    "Apple reports quarterly earnings of $90 billion, slightly below analyst expectations",
    "UN climate report warns of accelerating sea level rise if emissions are not reduced by 2030",
    "Federal investigators charge former bank executive with securities fraud in $200 million scheme",
    "NASA's James Webb Telescope captures detailed images of distant galaxy formation 13 billion years ago",
    "Local school district implements new reading program, test scores improve by 12 percent year over year",
    "Pharmaceutical company announces Phase 3 trial results showing 78 percent efficacy for new diabetes drug",
    "City council approves $50 million affordable housing development after years of community negotiations",
    "European Central Bank holds interest rates steady, citing mixed economic signals in the eurozone",
    "Researchers at Johns Hopkins publish peer-reviewed study on effectiveness of Mediterranean diet",
    "State legislature passes new data privacy law requiring companies to disclose data collection practices",
    "Commerce Department reports GDP grew at 2.1 percent annual rate in the third quarter",
    "International treaty signed by 40 nations to phase out single-use plastics by 2030",
    "Fire department responds to warehouse blaze in industrial district, no casualties reported",
    "National Weather Service issues winter storm warning for northeastern states this weekend",
    "Health officials confirm measles outbreak linked to unvaccinated cluster in three counties",
    "Transportation Department releases report on highway safety improvements over the past decade",
    "University researchers develop new algorithm that improves medical image analysis accuracy",
    "Senate confirms new ambassador to Germany in 72-28 bipartisan vote on Thursday",
    "Stock markets close mixed on Friday as investors weigh latest Federal Reserve statements",
    "State attorney general files antitrust lawsuit against major technology company over data practices",
    "Scientists discover new deep-sea species off the coast of New Zealand in recent expedition",
    "Labor unions and management reach four-year contract agreement, ending month-long negotiations",
    "Public health agency reports 15 percent decline in smoking rates over the past five years",
]


def preprocess(text):
    text = text.lower()
    text = re.sub(r'http\S+|www\S+', '', text)
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    words = [stemmer.stem(w) for w in text.split()
             if w not in stop_words and len(w) > 2]
    return ' '.join(words)


def extract_features(text):
    caps_ratio = sum(1 for c in text if c.isupper()) / max(len(text), 1)
    sensational = ['shocking', 'bombshell', 'exposed', 'breaking', 'urgent',
                   'secret', 'hidden', 'truth', 'alert', 'proof', 'leaked',
                   'miracle', 'cure', 'banned', 'censored', 'silenced',
                   'unbelievable']
    return {
        'caps_ratio': round(caps_ratio, 3),
        'exclamation_count': text.count('!'),
        'question_count': text.count('?'),
        'sensational_words': sum(1 for w in sensational if w in text.lower()),
        'word_count': len(text.split()),
        'caps_words': sum(1 for w in text.split() if w.isupper() and len(w) > 2),
    }


# ── Train model ──────────────────────────────────────────
texts = FAKE_SAMPLES + REAL_SAMPLES
labels = ['FAKE'] * len(FAKE_SAMPLES) + ['REAL'] * len(REAL_SAMPLES)
pipeline = Pipeline([
    ('tfidf', TfidfVectorizer(max_features=5000, ngram_range=(1, 2), min_df=1)),
    ('clf',   LogisticRegression(C=1.0, max_iter=1000, random_state=42)),
])
pipeline.fit([preprocess(t) for t in texts], labels)


# ── Routes ───────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/ml/healthz')
def health():
    return jsonify({'status': 'ok', 'model': 'TF-IDF + LogisticRegression',
                    'samples': len(texts)})


@app.route('/ml/predict', methods=['POST'])
def predict():
    data = request.get_json()
    if not data or 'text' not in data:
        return jsonify({'error': 'Missing text field'}), 400

    text = data['text'].strip()
    if len(text) < 10:
        return jsonify({'error': 'Text too short (min 10 characters).'}), 400

    prediction  = pipeline.predict([preprocess(text)])[0]
    probs       = pipeline.predict_proba([preprocess(text)])[0]
    prob_dict   = dict(zip(pipeline.classes_.tolist(), probs))
    confidence  = float(max(probs)) * 100
    features    = extract_features(text)

    reasons = []
    if prediction == 'FAKE':
        if features['caps_ratio'] > 0.15:
            reasons.append('Excessive use of capital letters')
        if features['exclamation_count'] > 1:
            reasons.append(f'Multiple exclamation marks ({features["exclamation_count"]})')
        if features['sensational_words'] > 0:
            reasons.append('Sensational or alarmist language detected')
        if features['caps_words'] > 2:
            reasons.append('Multiple fully capitalised words')
        if not reasons:
            reasons.append('Vocabulary patterns match known misinformation')
    else:
        if features['caps_ratio'] < 0.05:
            reasons.append('Measured, factual tone')
        if features['exclamation_count'] == 0:
            reasons.append('No sensational punctuation')
        if features['sensational_words'] == 0:
            reasons.append('No alarmist language detected')
        if not reasons:
            reasons.append('Vocabulary patterns match credible reporting')

    entry = {
        'id': len(prediction_history) + 1,
        'text': text[:120] + ('…' if len(text) > 120 else ''),
        'label': prediction,
        'confidence': round(confidence, 1),
        'timestamp': datetime.utcnow().isoformat() + 'Z',
    }
    prediction_history.insert(0, entry)
    if len(prediction_history) > 20:
        prediction_history.pop()

    return jsonify({
        'label': prediction,
        'confidence': round(confidence, 1),
        'fake_probability': round(float(prob_dict.get('FAKE', 0)) * 100, 1),
        'real_probability': round(float(prob_dict.get('REAL', 0)) * 100, 1),
        'features': features,
        'reasons': reasons,
    })


@app.route('/ml/history')
def history():
    return jsonify({'history': prediction_history})


@app.route('/ml/stats')
def stats():
    total = len(prediction_history)
    fake_count = sum(1 for h in prediction_history if h['label'] == 'FAKE')
    avg_conf = round(sum(h['confidence'] for h in prediction_history) / total, 1) if total else 0
    return jsonify({
        'total_analyzed': total,
        'fake_count': fake_count,
        'real_count': total - fake_count,
        'avg_confidence': avg_conf,
    })


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    app.run(host='0.0.0.0', port=port, debug=False)
