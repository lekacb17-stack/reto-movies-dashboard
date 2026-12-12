import streamlit as st
import pandas as pd
import firebase_admin
import psycopg2

from firebase_admin import credentials
from firebase_admin import firestore

# -----------------------------------
# CONFIGURACIÓN SECRETS
# -----------------------------------

DB_HOST = st.secrets["DB_HOST"]
DB_PORT = st.secrets["DB_PORT"]
DB_NAME = st.secrets["DB_NAME"]
DB_USER = st.secrets["DB_USER"]
DB_PASSWORD = st.secrets["DB_PASSWORD"]

# -----------------------------------
# CONEXIÓN FIREBASE
# -----------------------------------

firebase_config = dict(st.secrets["firebase"])

if not firebase_admin._apps:
    cred = credentials.Certificate(firebase_config)
    firebase_admin.initialize_app(cred)

db = firestore.client()

# -----------------------------------
# CONEXIÓN POSTGRESQL
# -----------------------------------

def get_pg_connection():

    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        sslmode="require"
    )

    return conn


# -----------------------------------
# FUNCIÓN PARA LEER MOVIES
# -----------------------------------

def get_movies():

    movies_list = []

    docs = db.collection("movies").stream()

    for doc in docs:
        movies_list.append(doc.to_dict())

    return pd.DataFrame(movies_list)


# -----------------------------------
# PRUEBA CONEXIÓN POSTGRESQL
# -----------------------------------

try:

    conn = get_pg_connection()

    conn.close()

    postgres_ok = True

except Exception as e:

    postgres_ok = False

    postgres_error = str(e)

# -----------------------------------
# DATAFRAME BASE
# -----------------------------------

df_movies = get_movies()

# -----------------------------------
# INTERFAZ
# -----------------------------------

st.title("Dashboard de Películas")

st.success("Conexión a Firestore exitosa")

if postgres_ok:

    st.success("PostgreSQL conectado")

else:

    st.error(
        f"Error PostgreSQL: {postgres_error}"
    )

# -----------------------------------
# MOSTRAR PELÍCULAS
# -----------------------------------

show_movies = st.sidebar.checkbox(
    "Mostrar películas"
)

if show_movies:

    st.header("Listado de películas")

    st.dataframe(df_movies)

# -----------------------------------
# BUSCAR PELÍCULA
# -----------------------------------

st.sidebar.subheader("Buscar película")

movie_name = st.sidebar.text_input(
    "Título"
)

if st.sidebar.button("Buscar"):

    results = df_movies[
        df_movies["name"].str.contains(
            movie_name,
            case=False,
            na=False
        )
    ]

    st.subheader("Resultados de búsqueda")

    st.dataframe(results)

# -----------------------------------
# FILTRAR POR DIRECTOR
# -----------------------------------

st.sidebar.subheader("Buscar por director")

directors = sorted(
    df_movies["director"].dropna().unique()
)

selected_director = st.sidebar.selectbox(
    "Selecciona un director",
    directors
)

if st.sidebar.button("Filtrar director"):

    director_movies = df_movies[
        df_movies["director"] == selected_director
    ]

    st.subheader(
        f"Películas de {selected_director}"
    )

    st.write(
        f"Total encontradas: {len(director_movies)}"
    )

    st.dataframe(director_movies)

# -----------------------------------
# NUEVA PELÍCULA
# -----------------------------------

st.sidebar.subheader("Agregar película")

new_name = st.sidebar.text_input(
    "Nombre de la película"
)

new_genre = st.sidebar.text_input(
    "Género"
)

new_director = st.sidebar.text_input(
    "Director"
)

new_company = st.sidebar.text_input(
    "Compañía"
)

if st.sidebar.button("Guardar película"):

    movie_data = {
        "name": new_name,
        "genre": new_genre,
        "director": new_director,
        "company": new_company
    }

    db.collection("movies").add(movie_data)

    st.success(
        "Película agregada correctamente"
    ) 

# -----------------------------------
# LIBRO DE VISITAS
# -----------------------------------

st.sidebar.subheader("Libro de visitas")

visitor_email = st.sidebar.text_input(
    "Correo electrónico"
)

visitor_comment = st.sidebar.text_area(
    "Comentario"
)

if st.sidebar.button("Guardar comentario"):

    try:

        conn = get_pg_connection()

        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO people (email, comment)
            VALUES (%s, %s)
            """,
            (visitor_email, visitor_comment)
        )

        conn.commit()

        cursor.close()

        conn.close()

        st.success(
            "Comentario guardado correctamente"
        )

    except Exception as e:

        st.error(
            f"Error: {e}"
        )

# -----------------------------------
# MOSTRAR COMENTARIOS
# -----------------------------------

if st.sidebar.button("Ver comentarios"):

    try:

        conn = get_pg_connection()

        query = """
        SELECT email, comment
        FROM people
        """

        comments_df = pd.read_sql(
            query,
            conn
        )

        conn.close()

        st.subheader(
            "Comentarios registrados"
        )

        st.dataframe(comments_df)

    except Exception as e:

        st.error(
            f"Error: {e}"
        )