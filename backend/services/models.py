import hashlib, math, re, json
from backend.config.settings import setting, secret, credential
DIM = 1536

def provider(): return setting('LLM_PROVIDER', 'none')

def client():
    from openai import OpenAI, AzureOpenAI
    if provider() == 'azure':
        key = secret('AZURE_OPENAI_API_KEY')
        args = {'azure_endpoint':setting('AZURE_OPENAI_ENDPOINT'),'api_version':setting('AZURE_OPENAI_API_VERSION','2024-10-21'), 'timeout':30, 'max_retries':1}
        if key: args['api_key']=key
        else:
            from azure.identity import get_bearer_token_provider
            args['azure_ad_token_provider']=get_bearer_token_provider(credential(),'https://cognitiveservices.azure.com/.default')
        return AzureOpenAI(**args)
    if provider() == 'openai': return OpenAI(api_key=secret('OPENAI_API_KEY'), timeout=30, max_retries=1)
    raise RuntimeError('No model provider configured')

def chat(system, user):
    model = setting('AZURE_OPENAI_CHAT_DEPLOYMENT') if provider()=='azure' else setting('OPENAI_MODEL','gpt-4o-mini')
    return client().chat.completions.create(model=model, messages=[{'role':'system','content':system},{'role':'user','content':user}]).choices[0].message.content or ''

def embed(text):
    if provider() != 'none':
        model=setting('AZURE_OPENAI_EMBEDDING_DEPLOYMENT') if provider()=='azure' else setting('OPENAI_EMBEDDING_MODEL','text-embedding-3-small')
        vec=client().embeddings.create(model=model,input=text).data[0].embedding
        if len(vec)!=DIM: raise ValueError('Embedding model must return 1536 dimensions')
        return vec
    # Offline demonstration only: deterministic hashed word counts, not a learned embedding model.
    vec=[0.0]*DIM
    for token in re.findall(r'[a-z0-9]+',text.lower()):
        idx=int.from_bytes(hashlib.sha256(token.encode()).digest()[:4],'big')%DIM
        vec[idx]+=1
    norm=math.sqrt(sum(x*x for x in vec)) or 1
    return [x/norm for x in vec]

def cosine(a,b):
    return sum(x*y for x,y in zip(a,b))/((math.sqrt(sum(x*x for x in a))*math.sqrt(sum(y*y for y in b))) or 1)


def chat_json(system, user, max_tokens=850):
    model = setting('AZURE_OPENAI_CHAT_DEPLOYMENT') if provider()=='azure' else setting('OPENAI_MODEL','gpt-4o-mini')
    response = client().chat.completions.create(
        model=model, messages=[{'role':'system','content':system},{'role':'user','content':user}],
        response_format={'type':'json_object'}, max_tokens=max_tokens)
    result=json.loads(response.choices[0].message.content or '{}')
    if not isinstance(result,dict): raise ValueError('Expected JSON object')
    return result
