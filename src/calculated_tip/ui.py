"""Interfaz gráfica en Tkinter para la calculadora de propinas."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
import sys
import tkinter as tk
from tkinter import messagebox, ttk

from calculated_tip.calculator import (
    ValidationError,
    calculate_tips,
    default_period_hours,
    format_decimal_es,
    format_eur,
    format_hourly_rate,
    format_hours,
    parse_decimal_input,
    parse_people_count,
    result_to_saved_record,
)
from calculated_tip.models import (
    DEFAULT_PERIOD_KEY,
    PERIOD_OPTIONS,
    RESPONSABLES,
    STANDARD_WEEKLY_TIERS,
    TIP_INPUT_PLACEHOLDER,
    EmployeeGroupInput,
    SavedTipRecord,
    TipCalculationResult,
)
from calculated_tip.storage import TipStorage

COLORS = {
    "bg": "#F1F5F9",
    "card": "#FFFFFF",
    "card_alt": "#F8FAFC",
    "border": "#CBD5E1",
    "primary": "#0F766E",
    "primary_hover": "#0D5E58",
    "primary_soft": "#CCFBF1",
    "text": "#0F172A",
    "muted": "#64748B",
    "placeholder": "#94A3B8",
    "success_bg": "#DCFCE7",
    "success_fg": "#166534",
    "warn_bg": "#FEF3C7",
    "warn_fg": "#92400E",
    "danger": "#DC2626",
}


@dataclass
class _TierRowWidgets:
    weekly_hours: int
    label: str
    people_var: tk.StringVar
    hours_var: tk.StringVar
    total_hours_var: tk.StringVar
    hours_customized: bool = False


class TipCalculatorApp:
    """Aplicación principal de escritorio para calcular y guardar propinas."""

    def __init__(self, root: tk.Tk, storage: TipStorage | None = None) -> None:
        self.root = root
        self.storage = storage or TipStorage()

        self._tip_placeholder_active = True
        self._last_result: TipCalculationResult | None = None
        self._tier_rows: dict[int, _TierRowWidgets] = {}
        self._custom_entries: list[EmployeeGroupInput] = []
        self._period_label_to_key = {opt.label: key for key, opt in PERIOD_OPTIONS.items()}
        self._syncing_hours = False

        self.responsable_var = tk.StringVar(value="")
        self.tip_var = tk.StringVar(value="")
        self.period_var = tk.StringVar(value=PERIOD_OPTIONS[DEFAULT_PERIOD_KEY].label)

        self.custom_label_var = tk.StringVar(value="")
        self.custom_people_var = tk.StringVar(value="1")
        self.custom_hours_var = tk.StringVar(value="")

        self.status_var = tk.StringVar(value="")
        self.kpi_total_var = tk.StringVar(value="—")
        self.kpi_hours_var = tk.StringVar(value="—")
        self.kpi_rate_var = tk.StringVar(value="—")
        self.kpi_people_var = tk.StringVar(value="—")
        self.distributed_var = tk.StringVar(value="")

        self._configure_window()
        self._configure_styles()
        self._build_layout()
        self._load_previous_record()

    def _configure_window(self) -> None:
        self.root.title("Calculated Tip — Calculadora de Propinas")
        self.root.geometry("1080x720")
        self.root.minsize(920, 620)
        self.root.configure(bg=COLORS["bg"])

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(".", font=("Segoe UI", 10), background=COLORS["bg"], foreground=COLORS["text"])
        style.configure("TFrame", background=COLORS["bg"])
        style.configure("Card.TFrame", background=COLORS["card"])
        style.configure("AltCard.TFrame", background=COLORS["card_alt"])
        style.configure("TLabel", background=COLORS["card"], foreground=COLORS["text"])
        style.configure("Bg.TLabel", background=COLORS["bg"], foreground=COLORS["text"])
        style.configure(
            "Title.TLabel",
            background=COLORS["bg"],
            foreground=COLORS["text"],
            font=("Segoe UI", 18, "bold"),
        )
        style.configure(
            "Subtitle.TLabel",
            background=COLORS["bg"],
            foreground=COLORS["muted"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "CardTitle.TLabel",
            background=COLORS["card"],
            foreground=COLORS["text"],
            font=("Segoe UI", 11, "bold"),
        )
        style.configure(
            "Muted.TLabel",
            background=COLORS["card"],
            foreground=COLORS["muted"],
            font=("Segoe UI", 9),
        )
        style.configure(
            "Primary.TButton",
            background=COLORS["primary"],
            foreground="#FFFFFF",
            font=("Segoe UI", 10, "bold"),
            padding=(14, 8),
            borderwidth=0,
        )
        style.map(
            "Primary.TButton",
            background=[("active", COLORS["primary_hover"]), ("pressed", COLORS["primary_hover"])],
        )
        style.configure(
            "Secondary.TButton",
            background="#E2E8F0",
            foreground=COLORS["text"],
            font=("Segoe UI", 10),
            padding=(12, 8),
            borderwidth=0,
        )
        style.map("Secondary.TButton", background=[("active", "#CBD5E1")])
        style.configure(
            "Small.TButton",
            background="#E2E8F0",
            foreground=COLORS["text"],
            font=("Segoe UI", 9),
            padding=(8, 4),
            borderwidth=0,
        )
        style.configure(
            "Treeview",
            background="#FFFFFF",
            fieldbackground="#FFFFFF",
            foreground=COLORS["text"],
            rowheight=28,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Treeview.Heading",
            background="#F1F5F9",
            foreground=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
        )

    def _create_card(self, parent: tk.Widget, bg: str | None = None) -> tk.Frame:
        return tk.Frame(
            parent,
            bg=bg or COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=14,
            pady=10,
        )

    def _build_layout(self) -> None:
        outer = tk.Frame(self.root, bg=COLORS["bg"], padx=16, pady=12)
        outer.pack(fill="both", expand=True)

        # Cabecera principal
        header = tk.Frame(outer, bg=COLORS["bg"])
        header.pack(fill="x", pady=(0, 8))

        ttk.Label(header, text="Calculated Tip — Reparto de Propinas", style="Title.TLabel").pack(
            anchor="w"
        )
        ttk.Label(
            header,
            text="Gestión rápida y proporcional por horas trabajadas (periodo quincenal por defecto)",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(2, 0))

        # Contenedor principal de dos columnas
        columns = tk.Frame(outer, bg=COLORS["bg"])
        columns.pack(fill="both", expand=True)
        columns.columnconfigure(0, weight=11, uniform="col")
        columns.columnconfigure(1, weight=10, uniform="col")
        columns.rowconfigure(0, weight=1)

        left_col = tk.Frame(columns, bg=COLORS["bg"])
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        right_col = tk.Frame(columns, bg=COLORS["bg"])
        right_col.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        self._build_general_card(left_col)
        self._build_tiers_card(left_col)
        self._build_custom_hours_card(left_col)
        self._build_actions_bar(left_col)

        self._build_results_card(right_col)
        self._build_previous_record_card(right_col)

    def _build_general_card(self, parent: tk.Widget) -> None:
        card = self._create_card(parent)
        card.pack(fill="x", pady=(0, 10))

        ttk.Label(card, text="1. Datos del bote y responsable", style="CardTitle.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10)
        )

        # Responsable (Yesti / Juanma / Marianela)
        ttk.Label(card, text="Responsable *").grid(row=1, column=0, sticky="w", pady=(0, 8))
        resp_frame = tk.Frame(card, bg=COLORS["card"])
        resp_frame.grid(row=1, column=1, sticky="w", pady=(0, 8))

        for name in RESPONSABLES:
            rb = tk.Radiobutton(
                resp_frame,
                text=name,
                value=name,
                variable=self.responsable_var,
                indicatoron=False,
                width=10,
                font=("Segoe UI", 9, "bold"),
                bg="#F1F5F9",
                fg=COLORS["text"],
                selectcolor=COLORS["primary_soft"],
                activebackground="#E2E8F0",
                relief="solid",
                bd=1,
                padx=6,
                pady=5,
                cursor="hand2",
            )
            rb.pack(side="left", padx=(0, 8))

        # Total de propina con placeholder obligatorio
        ttk.Label(card, text="Total de propina (€) *").grid(row=2, column=0, sticky="w", pady=(0, 8))
        tip_box = tk.Frame(card, bg=COLORS["card"])
        tip_box.grid(row=2, column=1, sticky="ew", pady=(0, 8))

        self.tip_entry = tk.Entry(
            tip_box,
            textvariable=self.tip_var,
            font=("Segoe UI", 11),
            fg=COLORS["placeholder"],
            bg="#FFFFFF",
            relief="solid",
            bd=1,
            width=26,
        )
        self.tip_entry.pack(side="left", fill="x", expand=True, ipady=4)
        self.tip_entry.insert(0, TIP_INPUT_PLACEHOLDER)
        self.tip_entry.bind("<FocusIn>", self._on_tip_focus_in)
        self.tip_entry.bind("<FocusOut>", self._on_tip_focus_out)
        self.tip_entry.bind("<Return>", lambda _event: self.on_calculate(save=True))

        ttk.Label(tip_box, text="€", font=("Segoe UI", 11, "bold")).pack(side="left", padx=(8, 0))

        # Periodo de reparto
        ttk.Label(card, text="Periodo de reparto").grid(row=3, column=0, sticky="w")
        period_combo = ttk.Combobox(
            card,
            textvariable=self.period_var,
            values=[opt.label for opt in PERIOD_OPTIONS.values()],
            state="readonly",
            width=28,
        )
        period_combo.grid(row=3, column=1, sticky="w")
        period_combo.bind("<<ComboboxSelected>>", self._on_period_changed)

        card.columnconfigure(0, minsize=155)
        card.columnconfigure(1, weight=1)

    def _build_tiers_card(self, parent: tk.Widget) -> None:
        card = self._create_card(parent)
        card.pack(fill="x", pady=(0, 10))

        top_row = tk.Frame(card, bg=COLORS["card"])
        top_row.pack(fill="x", pady=(0, 8))

        ttk.Label(top_row, text="2. Empleados por jornada semanal", style="CardTitle.TLabel").pack(
            side="left"
        )
        ttk.Button(
            top_row,
            text="Restablecer horas estándar",
            style="Small.TButton",
            command=self._reset_standard_hours,
        ).pack(side="right")

        grid = tk.Frame(card, bg=COLORS["card"])
        grid.pack(fill="x")

        headers = ("Jornada", "Nº Personas", "Horas reales / pers.", "Subtotal horas")
        for col_idx, text in enumerate(headers):
            ttk.Label(
                grid,
                text=text,
                font=("Segoe UI", 9, "bold"),
                foreground=COLORS["muted"],
            ).grid(row=0, column=col_idx, sticky="w", padx=(0, 12), pady=(0, 6))

        period_key = self._current_period_key()
        for row_idx, weekly_hours in enumerate(STANDARD_WEEKLY_TIERS, start=1):
            label = f"{weekly_hours}H"
            people_var = tk.StringVar(value="0")
            std_hours = default_period_hours(weekly_hours, period_key)
            hours_var = tk.StringVar(value=format_decimal_es(std_hours, 2, trim_trailing_zeros=True))
            total_hours_var = tk.StringVar(value="0 h (no cuenta)")

            tier_row = _TierRowWidgets(
                weekly_hours=weekly_hours,
                label=label,
                people_var=people_var,
                hours_var=hours_var,
                total_hours_var=total_hours_var,
            )
            self._tier_rows[weekly_hours] = tier_row

            ttk.Label(
                grid,
                text=f"Personas de {label} ({weekly_hours} h/sem)",
                font=("Segoe UI", 10, "bold" if weekly_hours == 40 else "normal"),
            ).grid(row=row_idx, column=0, sticky="w", padx=(0, 12), pady=4)

            spin = ttk.Spinbox(
                grid,
                from_=0,
                to=500,
                textvariable=people_var,
                width=7,
                justify="center",
            )
            spin.grid(row=row_idx, column=1, sticky="w", padx=(0, 12), pady=3)
            spin.bind("<FocusIn>", self._select_all_on_zero)

            hours_entry = ttk.Entry(grid, textvariable=hours_var, width=10, justify="center")
            hours_entry.grid(row=row_idx, column=2, sticky="w", padx=(0, 12), pady=3)
            hours_entry.bind("<KeyRelease>", lambda _e, wh=weekly_hours: self._mark_hours_custom(wh))

            ttk.Label(
                grid,
                textvariable=total_hours_var,
                foreground=COLORS["muted"],
                font=("Segoe UI", 9),
            ).grid(row=row_idx, column=3, sticky="w", pady=4)

            people_var.trace_add("write", lambda *_args, wh=weekly_hours: self._update_tier_preview(wh))
            hours_var.trace_add("write", lambda *_args, wh=weekly_hours: self._update_tier_preview(wh))

        ttk.Label(
            card,
            text="Si un grupo tiene 0 personas (p. ej. 10H), no se toma en cuenta en el cálculo.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(8, 0))

    def _build_custom_hours_card(self, parent: tk.Widget) -> None:
        card = self._create_card(parent)
        card.pack(fill="x", pady=(0, 10))

        ttk.Label(
            card,
            text="3. Ajustes individuales / horas reales (opcional)",
            style="CardTitle.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            card,
            text="Útil para ausencias, bajas o turnos extra con horas distintas al estándar.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(2, 8))

        form = tk.Frame(card, bg=COLORS["card"])
        form.pack(fill="x")

        ttk.Label(form, text="Nota", style="Muted.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(form, text="Pers.", style="Muted.TLabel").grid(row=0, column=1, sticky="w", padx=6)
        ttk.Label(form, text="Horas reales", style="Muted.TLabel").grid(row=0, column=2, sticky="w")

        ttk.Entry(form, textvariable=self.custom_label_var, width=22).grid(
            row=1, column=0, sticky="ew", pady=(2, 0)
        )
        ttk.Spinbox(form, from_=1, to=100, textvariable=self.custom_people_var, width=5).grid(
            row=1, column=1, padx=6, pady=(2, 0)
        )
        ttk.Entry(form, textvariable=self.custom_hours_var, width=10).grid(
            row=1, column=2, pady=(2, 0)
        )
        ttk.Button(
            form,
            text="+ Añadir",
            style="Small.TButton",
            command=self._add_custom_entry,
        ).grid(row=1, column=3, padx=(8, 0), pady=(2, 0))

        form.columnconfigure(0, weight=1)

        list_frame = tk.Frame(card, bg=COLORS["card"])
        list_frame.pack(fill="x", pady=(8, 0))

        self.custom_listbox = tk.Listbox(
            list_frame,
            height=2,
            font=("Segoe UI", 9),
            bg="#F8FAFC",
            fg=COLORS["text"],
            relief="solid",
            bd=1,
            highlightthickness=0,
        )
        self.custom_listbox.pack(side="left", fill="x", expand=True)

        ttk.Button(
            list_frame,
            text="Quitar",
            style="Small.TButton",
            command=self._remove_selected_custom,
        ).pack(side="left", padx=(8, 0), anchor="n")

    def _build_actions_bar(self, parent: tk.Widget) -> None:
        bar = tk.Frame(parent, bg=COLORS["bg"])
        bar.pack(fill="x", pady=(2, 0))

        ttk.Button(
            bar,
            text="Calcular y guardar",
            style="Primary.TButton",
            command=lambda: self.on_calculate(save=True),
        ).pack(side="left")

        ttk.Button(
            bar,
            text="Previsualizar",
            style="Secondary.TButton",
            command=lambda: self.on_calculate(save=False),
        ).pack(side="left", padx=(8, 0))

        ttk.Button(
            bar,
            text="Limpiar campos",
            style="Secondary.TButton",
            command=self.clear_form,
        ).pack(side="right")

    def _build_results_card(self, parent: tk.Widget) -> None:
        card = self._create_card(parent)
        card.pack(fill="both", expand=True, pady=(0, 10))

        top = tk.Frame(card, bg=COLORS["card"])
        top.pack(fill="x", pady=(0, 10))
        ttk.Label(top, text="Resultado del reparto actual", style="CardTitle.TLabel").pack(side="left")

        self.status_badge = tk.Label(
            top,
            textvariable=self.status_var,
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=("Segoe UI", 9, "bold"),
            padx=8,
            pady=2,
        )
        self.status_badge.pack(side="right")

        # KPIs
        kpi_grid = tk.Frame(card, bg=COLORS["card"])
        kpi_grid.pack(fill="x", pady=(0, 10))
        for idx in range(4):
            kpi_grid.columnconfigure(idx, weight=1, uniform="kpi")

        kpis = (
            ("Bote total", self.kpi_total_var),
            ("Horas equipo", self.kpi_hours_var),
            ("Valor / hora", self.kpi_rate_var),
            ("Personas", self.kpi_people_var),
        )
        for idx, (caption, var) in enumerate(kpis):
            box = tk.Frame(
                kpi_grid,
                bg=COLORS["card_alt"],
                highlightbackground="#E2E8F0",
                highlightthickness=1,
                padx=8,
                pady=6,
            )
            box.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 4, 0))
            tk.Label(
                box, text=caption, bg=COLORS["card_alt"], fg=COLORS["muted"], font=("Segoe UI", 8)
            ).pack(anchor="w")
            tk.Label(
                box,
                textvariable=var,
                bg=COLORS["card_alt"],
                fg=COLORS["text"],
                font=("Segoe UI", 11, "bold"),
            ).pack(anchor="w")

        # Tabla de desglose
        cols = ("grupo", "personas", "horas", "por_persona", "subtotal")
        self.results_tree = ttk.Treeview(card, columns=cols, show="headings", height=5)
        self.results_tree.heading("grupo", text="Jornada")
        self.results_tree.heading("personas", text="Pers.")
        self.results_tree.heading("horas", text="Horas/pers.")
        self.results_tree.heading("por_persona", text="Propina c/u")
        self.results_tree.heading("subtotal", text="Total grupo")

        self.results_tree.column("grupo", width=115, anchor="w")
        self.results_tree.column("personas", width=55, anchor="center")
        self.results_tree.column("horas", width=85, anchor="center")
        self.results_tree.column("por_persona", width=95, anchor="e")
        self.results_tree.column("subtotal", width=95, anchor="e")
        self.results_tree.pack(fill="both", expand=True)

        bottom = tk.Frame(card, bg=COLORS["card"])
        bottom.pack(fill="x", pady=(10, 0))

        ttk.Label(
            bottom,
            textvariable=self.distributed_var,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")

        self.copy_button = ttk.Button(
            bottom,
            text="Copiar resumen",
            style="Small.TButton",
            command=self._copy_current_summary,
            state="disabled",
        )
        self.copy_button.pack(side="right")

    def _build_previous_record_card(self, parent: tk.Widget) -> None:
        card = self._create_card(parent, bg=COLORS["card_alt"])
        card.pack(fill="x")

        ttk.Label(
            card,
            text="Último reparto guardado (anterior)",
            font=("Segoe UI", 11, "bold"),
            background=COLORS["card_alt"],
        ).pack(anchor="w", pady=(0, 8))

        self.prev_container = tk.Frame(card, bg=COLORS["card_alt"])
        self.prev_container.pack(fill="x")

        self.prev_empty_label = ttk.Label(
            self.prev_container,
            text="Todavía no hay ningún reparto guardado.",
            background=COLORS["card_alt"],
            foreground=COLORS["muted"],
        )

        self.prev_details_frame = tk.Frame(self.prev_container, bg=COLORS["card_alt"])
        self.prev_resp_var = tk.StringVar()
        self.prev_total_var = tk.StringVar()
        self.prev_date_var = tk.StringVar()
        self.prev_summary_var = tk.StringVar()

        fields = (
            ("Responsable:", self.prev_resp_var),
            ("Total:", self.prev_total_var),
            ("Fecha:", self.prev_date_var),
        )
        for row_idx, (lbl, var) in enumerate(fields):
            tk.Label(
                self.prev_details_frame,
                text=lbl,
                bg=COLORS["card_alt"],
                fg=COLORS["muted"],
                font=("Segoe UI", 9, "bold"),
            ).grid(row=row_idx, column=0, sticky="w", padx=(0, 8), pady=2)
            tk.Label(
                self.prev_details_frame,
                textvariable=var,
                bg=COLORS["card_alt"],
                fg=COLORS["text"],
                font=("Segoe UI", 10, "bold" if row_idx == 1 else "normal"),
            ).grid(row=row_idx, column=1, sticky="w", pady=2)

        tk.Label(
            self.prev_details_frame,
            text="Resumen:",
            bg=COLORS["card_alt"],
            fg=COLORS["muted"],
            font=("Segoe UI", 9, "bold"),
        ).grid(row=3, column=0, sticky="nw", padx=(0, 8), pady=(4, 0))

        self.prev_summary_label = tk.Label(
            self.prev_details_frame,
            textvariable=self.prev_summary_var,
            bg=COLORS["card_alt"],
            fg=COLORS["text"],
            font=("Segoe UI", 9),
            justify="left",
            wraplength=340,
        )
        self.prev_summary_label.grid(row=3, column=1, sticky="w", pady=(4, 0))
        self.prev_details_frame.columnconfigure(1, weight=1)

    def _current_period_key(self) -> str:
        return self._period_label_to_key.get(self.period_var.get(), DEFAULT_PERIOD_KEY)

    def _select_all_on_zero(self, event: tk.Event) -> None:
        widget = event.widget
        if isinstance(widget, tk.Entry) and widget.get().strip() == "0":
            self.root.after_idle(lambda: widget.selection_range(0, tk.END))

    def _on_tip_focus_in(self, _event: tk.Event) -> None:
        if self._tip_placeholder_active:
            self.tip_entry.delete(0, tk.END)
            self.tip_entry.config(fg=COLORS["text"])
            self._tip_placeholder_active = False

    def _on_tip_focus_out(self, _event: tk.Event) -> None:
        if not self.tip_var.get().strip():
            self._set_tip_placeholder()

    def _set_tip_placeholder(self) -> None:
        self._tip_placeholder_active = True
        self.tip_entry.delete(0, tk.END)
        self.tip_entry.insert(0, TIP_INPUT_PLACEHOLDER)
        self.tip_entry.config(fg=COLORS["placeholder"])

    def get_raw_tip_input(self) -> str:
        """Devuelve el texto ingresado de propina, o cadena vacía si solo está el placeholder."""
        if self._tip_placeholder_active:
            return ""
        return self.tip_var.get()

    def set_tip_input(self, value: str) -> None:
        """Establece el valor del campo de propina desactivando el placeholder."""
        cleaned = value.strip()
        if not cleaned:
            self._set_tip_placeholder()
            return
        self._tip_placeholder_active = False
        self.tip_entry.delete(0, tk.END)
        self.tip_entry.insert(0, cleaned)
        self.tip_entry.config(fg=COLORS["text"])

    def _on_period_changed(self, _event: tk.Event) -> None:
        period_key = self._current_period_key()
        self._syncing_hours = True
        try:
            for weekly_hours, row in self._tier_rows.items():
                if not row.hours_customized:
                    std_hours = default_period_hours(weekly_hours, period_key)
                    row.hours_var.set(format_decimal_es(std_hours, 2, trim_trailing_zeros=True))
                self._update_tier_preview(weekly_hours)
        finally:
            self._syncing_hours = False

    def _reset_standard_hours(self) -> None:
        period_key = self._current_period_key()
        self._syncing_hours = True
        try:
            for weekly_hours, row in self._tier_rows.items():
                row.hours_customized = False
                std_hours = default_period_hours(weekly_hours, period_key)
                row.hours_var.set(format_decimal_es(std_hours, 2, trim_trailing_zeros=True))
                self._update_tier_preview(weekly_hours)
        finally:
            self._syncing_hours = False

    def _mark_hours_custom(self, weekly_hours: int) -> None:
        if not self._syncing_hours:
            self._tier_rows[weekly_hours].hours_customized = True

    def _update_tier_preview(self, weekly_hours: int) -> None:
        row = self._tier_rows[weekly_hours]
        try:
            people = parse_people_count(row.people_var.get(), f"Personas de {row.label}")
        except ValidationError:
            row.total_hours_var.set("Cantidad inválida")
            return

        if people == 0:
            row.total_hours_var.set("0 h (no cuenta)")
            return

        try:
            hours = parse_decimal_input(row.hours_var.get(), f"Horas {row.label}")
        except ValidationError:
            row.total_hours_var.set("Horas inválidas")
            return

        total = Decimal(people) * hours
        row.total_hours_var.set(format_hours(total))

    def _add_custom_entry(self) -> None:
        try:
            people = parse_people_count(self.custom_people_var.get(), "Personas (ajuste)")
            if people <= 0:
                raise ValidationError("La cantidad de personas en el ajuste debe ser al menos 1.")
            hours = parse_decimal_input(self.custom_hours_var.get(), "Horas reales")
        except ValidationError as exc:
            messagebox.showwarning("Dato inválido", str(exc), parent=self.root)
            return

        label = self.custom_label_var.get().strip() or "Ajuste individual"
        entry = EmployeeGroupInput(
            label=label,
            people_count=people,
            hours_per_person=hours,
            weekly_hours=None,
            is_custom=True,
        )
        self._custom_entries.append(entry)
        self.custom_listbox.insert(
            tk.END, f"{entry.label} — {entry.people_count} pers. × {format_hours(entry.hours_per_person)}"
        )

        self.custom_label_var.set("")
        self.custom_people_var.set("1")
        self.custom_hours_var.set("")

    def _remove_selected_custom(self) -> None:
        selection = self.custom_listbox.curselection()
        if not selection:
            return
        idx = int(selection[0])
        self.custom_listbox.delete(idx)
        del self._custom_entries[idx]

    def _collect_groups(self) -> list[EmployeeGroupInput]:
        groups: list[EmployeeGroupInput] = []
        for weekly_hours in STANDARD_WEEKLY_TIERS:
            row = self._tier_rows[weekly_hours]
            people = parse_people_count(row.people_var.get(), f"Personas de {row.label}")
            if people == 0:
                groups.append(
                    EmployeeGroupInput(
                        label=row.label,
                        people_count=0,
                        hours_per_person=Decimal("0"),
                        weekly_hours=weekly_hours,
                    )
                )
                continue

            hours = parse_decimal_input(row.hours_var.get(), f"Horas reales ({row.label})")
            groups.append(
                EmployeeGroupInput(
                    label=row.label,
                    people_count=people,
                    hours_per_person=hours,
                    weekly_hours=weekly_hours,
                )
            )

        groups.extend(self._custom_entries)
        return groups

    def on_calculate(self, save: bool = True, now: datetime | None = None) -> TipCalculationResult | None:
        """Valida los inputs, ejecuta el cálculo y opcionalmente guarda el último registro."""
        try:
            total_tip = parse_decimal_input(self.get_raw_tip_input(), "Total de propina")
            groups = self._collect_groups()
            result = calculate_tips(
                total_tip=total_tip,
                groups=groups,
                responsable=self.responsable_var.get(),
                period_key=self._current_period_key(),
                calculated_at=now,
            )
        except ValidationError as exc:
            messagebox.showwarning("Revisa los datos", str(exc), parent=self.root)
            return None

        self._last_result = result
        self._render_result(result, saved=save)

        if save:
            record = result_to_saved_record(result)
            self.storage.save_record(record)
            self._render_previous_record(record)

        return result

    def _render_result(self, result: TipCalculationResult, saved: bool) -> None:
        self.kpi_total_var.set(format_eur(result.total_tip))
        self.kpi_hours_var.set(format_hours(result.total_hours))
        self.kpi_rate_var.set(format_hourly_rate(result.hourly_rate))
        self.kpi_people_var.set(str(result.total_people))

        for item_id in self.results_tree.get_children():
            self.results_tree.delete(item_id)

        for item in result.breakdown:
            self.results_tree.insert(
                "",
                tk.END,
                values=(
                    item.label,
                    item.people_count,
                    format_hours(item.hours_per_person),
                    format_eur(item.tip_per_person),
                    format_eur(item.group_total_tip),
                ),
            )

        dist_text = f"Total repartido: {format_eur(result.total_distributed)}"
        if result.rounding_difference != Decimal("0.00"):
            sign = "+" if result.rounding_difference > 0 else ""
            dist_text += f"  (Diferencia redondeo: {sign}{format_eur(result.rounding_difference)})"
        self.distributed_var.set(dist_text)

        if saved:
            self.status_var.set("Guardado como último reparto")
            self.status_badge.config(bg=COLORS["success_bg"], fg=COLORS["success_fg"])
        else:
            self.status_var.set("Vista previa (sin guardar)")
            self.status_badge.config(bg=COLORS["warn_bg"], fg=COLORS["warn_fg"])

        self.copy_button.config(state="normal")

    def _load_previous_record(self) -> None:
        record = self.storage.load_last_record()
        self._render_previous_record(record)

    def _render_previous_record(self, record: SavedTipRecord | None) -> None:
        if record is None:
            self.prev_details_frame.pack_forget()
            self.prev_empty_label.pack(anchor="w")
            return

        self.prev_empty_label.pack_forget()
        self.prev_resp_var.set(record.responsable)
        self.prev_total_var.set(record.formatted_total)
        self.prev_date_var.set(record.fecha)
        self.prev_summary_var.set(record.resumen)
        self.prev_details_frame.pack(fill="x")

    def _copy_current_summary(self) -> None:
        if self._last_result is None:
            return
        res = self._last_result
        lines = [
            f"Reparto de propinas ({res.period_label})",
            f"Responsable: {res.responsable}",
            f"Fecha: {res.calculated_at.strftime('%d/%m/%Y %H:%M')}",
            f"Total bote: {format_eur(res.total_tip)} | Total horas: {format_hours(res.total_hours)} | Valor/h: {format_hourly_rate(res.hourly_rate)}",
            "Detalle por jornada:",
        ]
        for item in res.breakdown:
            lines.append(
                f"- {item.label} ({item.people_count} pers., {format_hours(item.hours_per_person)}): "
                f"{format_eur(item.tip_per_person)} c/u (Subtotal: {format_eur(item.group_total_tip)})"
            )
        text = "\n".join(lines)
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status_var.set("Resumen copiado al portapapeles")

    def clear_form(self) -> None:
        """Limpia los campos del formulario manteniendo el último registro guardado."""
        self.responsable_var.set("")
        self._set_tip_placeholder()
        self.period_var.set(PERIOD_OPTIONS[DEFAULT_PERIOD_KEY].label)
        self._syncing_hours = True
        try:
            for weekly_hours, row in self._tier_rows.items():
                row.people_var.set("0")
                row.hours_customized = False
                std_hours = default_period_hours(weekly_hours, DEFAULT_PERIOD_KEY)
                row.hours_var.set(format_decimal_es(std_hours, 2, trim_trailing_zeros=True))
                self._update_tier_preview(weekly_hours)
        finally:
            self._syncing_hours = False

        self._custom_entries.clear()
        self.custom_listbox.delete(0, tk.END)
        self.custom_label_var.set("")
        self.custom_people_var.set("1")
        self.custom_hours_var.set("")


def _enable_high_dpi() -> None:
    if sys.platform.startswith("win"):
        try:
            import ctypes

            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass


def launch_app(storage_path: str | None = None) -> None:
    """Inicia la ventana principal de Tkinter."""
    _enable_high_dpi()
    root = tk.Tk()
    storage = TipStorage(storage_path) if storage_path else TipStorage()
    TipCalculatorApp(root, storage=storage)
    root.mainloop()
