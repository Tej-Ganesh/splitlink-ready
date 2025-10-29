import os
import requests
import base64

def analyze_image_file(path):
    # Return dummy labels if no API key set
    if not os.environ.get('GOOGLE_API_KEY') and not os.environ.get('GOOGLE_APPLICATION_CREDENTIALS'):
        return ['wireless headphones', 'earbuds']

    api_key = os.environ.get('GOOGLE_API_KEY')
    if api_key:
        with open(path, 'rb') as f:
            content = base64.b64encode(f.read()).decode('utf-8')
        body = {
            'requests':[{
                'image':{'content': content},
                'features':[{'type':'LABEL_DETECTION','maxResults':5}]
            }]
        }
        resp = requests.post(f'https://vision.googleapis.com/v1/images:annotate?key={api_key}', json=body, timeout=15)
        data = resp.json()
        labels = []
        try:
            for a in data['responses'][0].get('labelAnnotations', []):
                labels.append(a['description'])
        except Exception:
            pass
        return labels or ['product']
    return ['product']
