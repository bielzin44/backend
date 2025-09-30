
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
import m3u8
import xml.etree.ElementTree as ET
import base64

app = FastAPI()

# --- Modelos Pydantic ---
class Channel(BaseModel):
    name: str
    url: str
    category: str = "Outros"

class User(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

# --- Autenticação (placeholder) ---
# Em um ambiente de produção, use um método de autenticação mais seguro (ex: JWT com chaves)
# e armazene credenciais de forma segura (ex: hashes de senha).

SECRET_KEY = "supersecretkey"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Usuários de exemplo (em produção, use um banco de dados)
FAKE_USERS_DB = {
    "user": {"username": "user", "password": "password"}
}

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    # Em um ambiente real, use bcrypt.checkpw(password.encode('utf-8'), hashed_password)
    return plain_password == hashed_password # Apenas para demonstração

def get_user(username: str):
    if username in FAKE_USERS_DB:
        return FAKE_USERS_DB[username]
    return None

@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    user = get_user(form_data.username)
    if not user or not verify_password(form_data.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # Em um ambiente real, gere um JWT
    access_token = base64.b64encode(f"{user['username']}:{user['password']}".encode()).decode()
    return {"access_token": access_token, "token_type": "bearer"}

async def get_current_user(token: str = Depends(oauth2_scheme)):
    # Em um ambiente real, decodifique e valide o JWT
    try:
        decoded_token = base64.b64decode(token).decode()
        username, password = decoded_token.split(':', 1)
        user = get_user(username)
        if not user or user["password"] != password:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
        return user
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")

# --- Parser M3U/M3U8 ---
def parse_m3u(m3u_content: str) -> list[Channel]:
    channels = []
    playlist = m3u8.M3U8(m3u_content)

    for segment in playlist.segments:
        # Tenta extrair informações de #EXTINF
        name = "Unknown Channel"
        category = "Outros"
        if segment.title:
            name = segment.title
        
        # Tenta extrair categoria de tvg-group ou outras tags
        if segment.extra_properties and 'tvg-group' in segment.extra_properties:
            category = segment.extra_properties['tvg-group']
        elif segment.extra_properties and 'group-title' in segment.extra_properties:
            category = segment.extra_properties['group-title']

        channels.append(Channel(name=name, url=segment.uri, category=category))
    
    # Fallback para playlists que não são HLS (apenas lista de URLs)
    if not channels and '\n' in m3u_content:
        lines = m3u_content.splitlines()
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#'):
                # Assumimos que cada linha é uma URL de canal simples
                channels.append(Channel(name=line.split('/')[-1], url=line, category="Geral"))

    return channels

# --- Endpoints ---
@app.get("/channels", response_model=list[Channel])
async def get_channels(current_user: User = Depends(get_current_user)):
    # Exemplo de conteúdo M3U (em produção, carregue de um arquivo ou URL)
    m3u_example_content = """
#EXTM3U
#EXTINF:-1 tvg-id="Channel1" tvg-name="Canal Teste 1" tvg-logo="" group-title="Notícias",Canal Teste 1
http://example.com/stream/canal1.m3u8
#EXTINF:-1 tvg-id="Channel2" tvg-name="Canal Teste 2" tvg-logo="" group-title="Esportes",Canal Teste 2
http://example.com/stream/canal2.m3u8
#EXTINF:-1 tvg-id="Channel3" tvg-name="Canal Teste 3" tvg-logo="" group-title="Filmes",Canal Teste 3
http://example.com/stream/canal3.m3u8
"""
    return parse_m3u(m3u_example_content)

@app.get("/epg")
async def get_epg(current_user: User = Depends(get_current_user)):
    # Exemplo de conteúdo XMLTV (em produção, carregue de um arquivo ou gere dinamicamente)
    xmltv_example_content = """
<?xml version="1.0" encoding="UTF-8"?>
<tv>
  <channel id="Channel1">
    <display-name>Canal Teste 1</display-name>
  </channel>
  <programme start="20250930100000 +0000" stop="20250930110000 +0000" channel="Channel1">
    <title lang="pt">Notícias da Manhã</title>
    <desc lang="pt">As últimas notícias do dia.</desc>
  </programme>
  <programme start="20250930110000 +0000" stop="20250930120000 +0000" channel="Channel1">
    <title lang="pt">Previsão do Tempo</title>
    <desc lang="pt">Detalhes sobre o clima.</desc>
  </programme>
</tv>
"""
    return ET.fromstring(xmltv_example_content)

@app.get("/health")
async def health_check():
    return {"status": "ok"}


