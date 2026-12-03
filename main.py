from fastapi import FastAPI, Path, Query, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.encoders import jsonable_encoder
from fastapi.security import HTTPBearer
from pydantic import BaseModel, Field
from typing import Optional
from user_jwt import createToken, validateToken
from bd.database import Session, engine, Base
from models.movie import Movie as ModelMovie
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title='Aprendiendo FastAPi',
    description='Una api en los primeros pasos',
    version='0.0.1'
)

# Configuración de CORS para permitir peticiones desde el frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Permite conexiones desde cualquier origen/puerto
    allow_credentials=True,
    allow_methods=["*"],  # Permite GET, POST, PUT, DELETE, OPTIONS
    allow_headers=["*"],  # Permite enviar el encabezado Authorization con el JWT
)

# ... (El resto de tu código de main.py queda exactamente igual)

Base.metadata.create_all(bind=engine)

class BearerJWT(HTTPBearer):
    async def __call__(self, request: Request):
        auth = await super().__call__(request)
        try:
            data = validateToken(auth.credentials)
        except Exception:
            raise HTTPException(status_code=403, detail='Token inválido o mal formado')
        if data.get('email') != 'briandevita16@gmail.com':
            raise HTTPException(status_code=403, detail='Credenciales incorrectas')

class User(BaseModel):
    email: str
    password: str

class Movie(BaseModel):
    id: Optional[int] = None
    title: str = Field(default='Titulo de la pelicula', min_length=5, max_length=60)
    overview: str = Field(default='Descripcion de la pelicula', min_length=15, max_length=150)
    year: int = Field(default=2023, le=2026)
    rating: float = Field(ge=1, le=10)
    category: str = Field(default='Categoria', min_length=3, max_length=25)

@app.post('/login', tags=['authentication'])
def login(user: User):
    if user.email == 'briandevita16@gmail.com' and user.password == '123':
        token: str = createToken(user.model_dump())
        return JSONResponse(content=token)
    raise HTTPException(status_code=401, detail='Credenciales inválidas')

@app.get("/", tags=['inicio'])
def read_root():
    return HTMLResponse('<h2>Hola mundo!</h2>')

@app.get('/movies', tags=['Movies'], dependencies=[Depends(BearerJWT())])
def get_movies():
    db = Session()
    data = db.query(ModelMovie).all()
    db.close()
    return JSONResponse(content=jsonable_encoder(data))

@app.get('/movies/{id}', tags=['Movies'], status_code=200, dependencies=[Depends(BearerJWT())])
def get_movie(id: int = Path(ge=1, le=100)):
    db = Session()
    data = db.query(ModelMovie).filter(ModelMovie.id == id).first()
    db.close()
    if not data:
        return JSONResponse(status_code=404, content={'message': 'Recurso no encontrado'})
    return JSONResponse(status_code=200, content=jsonable_encoder(data))

@app.get('/movies/', tags=['Movies'], dependencies=[Depends(BearerJWT())])
def get_movies_by_category(category: str = Query(min_length=3, max_length=25)):
    db = Session()
    data = db.query(ModelMovie).filter(ModelMovie.category == category).all()
    db.close()
    return JSONResponse(content=jsonable_encoder(data))

@app.post('/movies', tags=['Movies'], status_code=201, dependencies=[Depends(BearerJWT())])
def create_movie(movie: Movie):
    db = Session()
    newMovie = ModelMovie(**movie.model_dump())
    db.add(newMovie)
    db.commit()
    db.refresh(newMovie)
    db.close()
    return JSONResponse(status_code=201, content={'message': 'Se ha cargado una nueva pelicula', 'movie': jsonable_encoder(newMovie)})

@app.put('/movies/{id}', tags=['Movies'], dependencies=[Depends(BearerJWT())])
def update_movie(id: int, movie: Movie):
    db = Session()
    data = db.query(ModelMovie).filter(ModelMovie.id == id).first()
    if not data:
        db.close()
        return JSONResponse(status_code=404, content={'message': 'Recurso no encontrado'})
    data.title = movie.title
    data.overview = movie.overview
    data.year = movie.year
    data.rating = movie.rating
    data.category = movie.category
    db.commit()
    db.close()
    return JSONResponse(status_code=200, content={'message': 'Se ha modificado la película'})

@app.delete('/movies/{id}', tags=['Movies'], dependencies=[Depends(BearerJWT())])
def delete_movie(id: int):
    db = Session()
    data = db.query(ModelMovie).filter(ModelMovie.id == id).first()
    if not data:
        db.close()
        return JSONResponse(status_code=404, content={'message': 'Recurso no encontrado'})
    db.delete(data)
    db.commit()
    db.close()
    return JSONResponse(status_code=200, content={'message': 'Se ha eliminado la película'})