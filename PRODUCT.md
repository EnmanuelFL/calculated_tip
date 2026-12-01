# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Encargados y responsables de turno de restaurante (actualmente `Yesti`, `Juanma` y `Marianela`) que gestionan el reparto periódico del bote de propinas entre todo el equipo, tanto desde el móvil/tablet en el propio restaurante como desde el ordenador de oficina.

## Product Purpose

Calcular y repartir el bote de propinas (`€`) de forma rápida, transparente y proporcional a las horas realmente trabajadas por cada empleado, evitando errores manuales y dejando constancia del último reparto realizado.

## Positioning

Herramienta ligera sin registro ni infraestructura externa que unifica una aplicación de escritorio (`Tkinter`), un servidor local para la red del restaurante y una vista web estática (`GitHub Pages`) con exactamente la misma fórmula proporcional, ajustes directos por bajas/extras y formato legible al instante.

## Operating Context

- **Periodicidad por defecto:** Quincenal (15 días / 2 semanas completas), con soporte también para periodos Semanal y Mensual.
- **Entorno dual de ejecución:**
  - **Escritorio (`Tkinter`):** `python main.py` en PC (Windows/macOS/Linux), con botón para lanzar la vista web en la red Wi-Fi local.
  - **Web (`docs/` + `web.py`):** Acceso desde navegador en móvil, tablet o PC (`python main.py --web` con persistencia compartida en `data/ultimo_reparto.json`, o estático en GitHub Pages con guardado en `localStorage`).
- **Flujo habitual:** Seleccionar responsable, introducir el bote total (`"Ingresa el total de propina"`), indicar personas por jornada (`40H`, `30H`, `20H`, `10H`), aplicar reducciones por bajas/ausencias o extras si los hubiera, previsualizar o calcular y guardar, y copiar el resumen para compartirlo con el equipo.

## Capabilities and Constraints

- **Jornadas estándar:** `40H`, `30H`, `20H` y `10H` semanales (multiplicadas por el periodo activo); los grupos con `0` personas se excluyen del cálculo.
- **Ajustes individuales:** Reducción de horas por bajas/ausencias sobre una jornada concreta (incluyendo baja completa de `0 h`) y suma de horas extra.
- **Precisión:** Cálculos monetarios en `Decimal` (Python) y redondeo a 2 decimales (`Valor / hora` con 2 decimales).
- **Estado actual vs. expansión futura:** En la versión actual los responsables son 3 nombres fijos (`Yesti`, `Juanma`, `Marianela`) y se conserva únicamente el último reparto guardado; está previsto poder editar los nombres de responsables y guardar un historial de varios repartos en futuras iteraciones.

## Brand Commitments

- **Nombre del producto:** `Calculated Tip`
- **Idioma:** Español (España), importes en euros (`€`), separador decimal con coma y fechas en formato `dd/mm/aaaa HH:MM`.

## Evidence on Hand

- Ejemplo de validación de referencia: bote de `600 €` en quincena con 3 personas de `20H` (`120 h`), 2 personas de `30H` (`120 h`) y 7 personas de `40H` (`560 h`) → `800 h` totales, `0,75 €/h`, repartiendo `30 €`, `45 €` y `60 €` por persona.
- Implementación verificada por suite de pruebas automatizadas (`tests/test_calculator.py`, `tests/test_storage.py`, `tests/test_ui.py`, `tests/test_web.py`).

## Product Principles

1. **Equidad verificable:** Cada euro repartido debe derivar directamente de las horas efectivas trabajadas y mostrar el valor por hora y subtotales con claridad.
2. **Rapidez en servicio:** Uso ágil en móvil, tablet y PC con controles táctiles directos, teclados numéricos adecuados y mínima fricción.
3. **Cero pérdida de contexto:** El último reparto guardado debe permanecer visible al reabrir la aplicación para consulta inmediata, y la previsualización nunca debe sobrescribirlo.
4. **Simplicidad antes que burocracia:** Sin cuentas, contraseñas ni dependencias pesadas; funciona tanto offline en el PC como publicado en GitHub Pages.

## Accessibility & Inclusion

- Uso mixto en dispositivos móviles, tablets y PC de escritorio: objetivos táctiles cómodos, tipografía legible, contraste claro y soporte responsive sin desbordamientos horizontales.
