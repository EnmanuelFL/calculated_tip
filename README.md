# Calculated Tip — Calculadora de Propinas para Restaurantes

Software de escritorio desarrollado en Python y Tkinter para calcular y gestionar el reparto proporcional y equitativo de propinas entre el equipo de un restaurante.

**Autor:** Enmanuel Feliciano Lemos  
**Fecha de inicio:** 30/11/2026  

## Características principales

- **Reparto proporcional por horas trabajadas:** Soporta periodo **Quincenal (15 días / 2 semanas)** por defecto, además de Semanal o Mensual.
- **Grupos de jornada estándar:** `40H`, `30H`, `20H` y `10H` semanales, ignorando automáticamente los grupos con `0` personas.
- **Ajuste de horas reales:** Permite modificar las horas efectivas por grupo o añadir empleados con horas reales personalizadas (ausencias, bajas, extras).
- **Control por responsable:** Selección obligatoria del responsable (`Yesti`, `Juanma` o `Marianela`) antes de registrar el cálculo.
- **Persistencia del reparto anterior:** Guarda el último reparto realizado (`Responsable`, `Total`, `Fecha` en formato `dd/mm/aaaa HH:MM` y `Resumen` por jornada) para consultarlo en la siguiente apertura.

## Requisitos

- Python 3.10 o superior (incluye `tkinter` en instalaciones estándar de Windows/macOS).

## Ejecución

```bash
python main.py
```

## Pruebas

```bash
python -m unittest discover -s tests -v
```
