# Calculated Tip — Calculadora de Propinas para Restaurantes

Software para calcular y gestionar el reparto proporcional y equitativo de propinas entre el equipo de un restaurante, con interfaz de escritorio en **Tkinter** y vista **Web responsive** adicional para ordenador, tablet y móvil.

**Autor:** Enmanuel Feliciano Lemos  
**Fecha de inicio:** 30/11/2026  

## Características principales

- **Reparto proporcional por horas trabajadas:** Soporta periodo **Quincenal (15 días / 2 semanas)** por defecto, además de Semanal o Mensual.
- **Grupos de jornada estándar:** `40H`, `30H`, `20H` y `10H` semanales, ignorando automáticamente los grupos con `0` personas.
- **Ajustes por bajas, ausencias o extras:** Descuenta horas de una jornada específica por bajas o añade horas extra.
- **Control por responsable:** Selección obligatoria del responsable (`Yesti`, `Juanma` o `Marianela`) antes de calcular.
- **Persistencia del reparto anterior:** Guarda el último reparto realizado (`Responsable`, `Total`, `Fecha` en formato `dd/mm/aaaa HH:MM` y tabla por jornada) compartido entre la versión de escritorio y la vista web.
- **Doble interfaz responsive:** App de escritorio en Tkinter (adaptable a escritorio, tablet y móvil) + vista Web accesible desde navegador en PC, tablet o teléfono móvil.

## Requisitos

- Python 3.10 o superior (sin dependencias externas de terceros).

## Ejecución

### Aplicación de escritorio (Tkinter)
```bash
python main.py
```
*(Desde la cabecera también puedes pulsar **Abrir vista Web** para lanzar el servidor web y abrirlo en el navegador.)*

### Vista Web directamente (PC, Móvil y Tablet en la misma red Wi-Fi)
```bash
python main.py --web
```
Por defecto escucha en el puerto `8000` (`http://127.0.0.1:8000`) y muestra la IP local para abrirlo desde móvil o tablet. Opciones disponibles: `--host`, `--port`, `--no-browser`.

### Publicación estática en GitHub Pages (`docs/`)
La carpeta `docs/` contiene la versión web estática con cálculo en el navegador y guardado local (`localStorage`) para usarla sin servidor Python.
1. Sube la rama `main` a GitHub.
2. En tu repositorio ve a **Settings → Pages**.
3. En **Source** elige **Deploy from a branch**, selecciona la rama **`main`** y la carpeta **`/docs`**, y guarda.

## Pruebas

```bash
python -m unittest discover -s tests -v
```
