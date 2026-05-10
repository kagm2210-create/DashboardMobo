# MOBO Shop Cancún Mall · Dashboard Analítico de Ventas

Dashboard interactivo de análisis comercial desarrollado con **Python + Dash + Plotly**,  
diseñado para la sucursal Cancún Mall de MOBO Shop.

---

## 📊 Funcionalidades

| Pestaña | Contenido |
|---------|-----------|
| **Resumen** | KPIs globales, ingresos diarios/mensuales, top productos, distribución por categoría |
| **Ventas** | Filtros interactivos por categoría y fecha, tendencia de unidades |
| **Productos** | Top 10 por ingreso, detalle de catálogo completo |
| **Promociones** | Uplift por campaña, comparativa con/sin promo, historial |
| **Inventario** | Cobertura en días, velocidad de rotación, alertas de stock |

---

## 🚀 Instalación local

```bash
# 1. Clonar el repositorio
git clone https://github.com/TU_USUARIO/mobo-dashboard.git
cd mobo-dashboard

# 2. Crear entorno virtual (recomendado)
python -m venv venv
source venv/bin/activate      # Mac / Linux
venv\Scripts\activate         # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Ejecutar
python app.py
```

Abrir en el navegador: **http://localhost:8050**

---

## ☁️ Deploy en Railway

### Opción A — Desde GitHub (recomendado)

1. Hacer **fork** o subir este repo a tu cuenta de GitHub.
2. Ir a [railway.app](https://railway.app) → **New Project** → **Deploy from GitHub repo**.
3. Seleccionar el repositorio.
4. Railway detecta automáticamente el `Procfile` y `requirements.txt`.
5. En **Settings → Networking** → generar un dominio público.
6. ✅ El dashboard estará disponible en la URL asignada.

### Opción B — Railway CLI

```bash
# Instalar CLI
npm i -g @railway/cli

# Login y deploy
railway login
railway init
railway up
railway domain   # genera URL pública
```

---

## 🗂️ Estructura del proyecto

```
mobo-dashboard/
├── app.py            # Aplicación Dash principal
├── data.py           # Generación y procesamiento de datos
├── requirements.txt  # Dependencias Python
├── Procfile          # Comando de arranque para Railway / Heroku
├── railway.toml      # Configuración Railway
├── .gitignore
└── README.md
```

---

## 🛠️ Stack tecnológico

- **Python 3.11+**
- **Dash 2.17** — framework de aplicaciones web analíticas
- **Plotly 5.22** — visualizaciones interactivas
- **Pandas / NumPy** — procesamiento de datos
- **Gunicorn** — servidor WSGI para producción

---

## 👩‍💻 Autora

Karla Angelica Guerrero Matos · AL03079856  
Universidad Tecmilenio · Campus Cancún  
Taller de Gestión Avanzada de Tecnologías de Información
