"""Interfaz gráfica responsive en Tkinter para la calculadora de propinas."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
import sys
import threading
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk
import webbrowser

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
    parse_saved_breakdown_rows,
    resolve_effective_groups,
    result_to_saved_record,
)
from calculated_tip.models import (
    DEFAULT_PERIOD_KEY,
    PERIOD_OPTIONS,
    RESPONSABLES,
    STANDARD_WEEKLY_TIERS,
    TIP_INPUT_PLACEHOLDER,
    EmployeeGroupInput,
    HourAdjustmentInput,
    SavedTipRecord,
    TipCalculationResult,
)
from calculated_tip.storage import TipStorage
from calculated_tip.web import create_web_server, get_local_ip

COLORS = {
    "bg": "#F2F1EC",
    "card": "#FFFFFF",
    "card_alt": "#ECEAE3",
    "table_header": "#E2DFD5",
    "border": "#C9C6BC",
    "primary": "#B81D65",
    "primary_hover": "#981552",
    "primary_soft": "#FDF2F7",
    "text": "#141413",
    "muted": "#4A4842",
    "placeholder": "#5C5952",
    "success_bg": "#E6F4EA",
    "success_fg": "#14532D",
    "warn_bg": "#FEF3C7",
    "warn_fg": "#78350F",
}

ZONE_RAMP_COLORS = ("#141413", "#3D3B36", "#6E6B63", "#A39F95", "#D8D5CC", "#B81D65")

DESKTOP_MIN_WIDTH = 880
TABLET_MIN_WIDTH = 580


@dataclass
class _TierRowWidgets:
    weekly_hours: int
    label: str
    title_label: ttk.Label
    people_var: tk.StringVar
    hours_var: tk.StringVar
    total_hours_var: tk.StringVar
    hours_customized: bool = False


class TipCalculatorApp:
    """Aplicación principal de escritorio responsive para calcular y guardar propinas."""

    def __init__(self, root: tk.Tk, storage: TipStorage | None = None) -> None:
        self.root = root
        self.storage = storage or TipStorage()

        self._tip_placeholder_active = True
        self._last_result: TipCalculationResult | None = None
        self._tier_rows: dict[int, _TierRowWidgets] = {}
        self._custom_entries: list[HourAdjustmentInput] = []
        self._period_label_to_key = {opt.label: key for key, opt in PERIOD_OPTIONS.items()}
        self._syncing_hours = False
        self._layout_mode: str = ""
        self._last_canvas_width: int = 0
        self._tree_marquee_state: dict[ttk.Treeview, dict[str, dict[str, int | str]]] = {}
        self._marquee_after_id: str | None = None
        self._tree_measure_font = tkfont.Font(family="Segoe UI", size=9)
        self._web_server = None
        self._web_thread: threading.Thread | None = None
        self._web_url: str = ""
        self._web_lan_url: str = ""

        self.responsable_var = tk.StringVar(value="")
        self.tip_var = tk.StringVar(value="")
        self.period_var = tk.StringVar(value=PERIOD_OPTIONS[DEFAULT_PERIOD_KEY].label)

        self.custom_mode_var = tk.StringVar(value="reducir")
        self.custom_tier_var = tk.StringVar(value="40H")
        self.custom_mode_var.trace_add("write", lambda *_args: self._on_custom_mode_changed())
        self.custom_label_var = tk.StringVar(value="")
        self.custom_people_var = tk.StringVar(value="1")
        self.custom_hours_var = tk.StringVar(value="")

        self.status_var = tk.StringVar(value="")
        self.kpi_total_var = tk.StringVar(value="—")
        self.kpi_hours_var = tk.StringVar(value="—")
        self.kpi_rate_var = tk.StringVar(value="—")
        self.kpi_people_var = tk.StringVar(value="—")
        self.distributed_var = tk.StringVar(value="")

        self.prev_resp_var = tk.StringVar()
        self.prev_total_var = tk.StringVar()
        self.prev_date_var = tk.StringVar()

        self._configure_window()
        self._configure_styles()
        self._build_layout()
        self._load_previous_record()

        self.root.update_idletasks()
        self._apply_responsive_layout(max(self.root.winfo_width(), 1080))

    def _configure_window(self) -> None:
        self.root.title("Calculated Tip")
        self.root.geometry("1100x780")
        self.root.minsize(360, 520)
        self.root.configure(bg=COLORS["bg"])
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(".", font=("Segoe UI", 10), background=COLORS["bg"], foreground=COLORS["text"])
        style.configure("TFrame", background=COLORS["bg"])
        style.configure("TLabel", background=COLORS["card"], foreground=COLORS["text"])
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
            background=COLORS["table_header"],
            foreground=COLORS["text"],
            font=("Segoe UI", 10),
            padding=(12, 8),
            borderwidth=0,
        )
        style.map("Secondary.TButton", background=[("active", COLORS["border"])])
        style.configure(
            "Small.TButton",
            background=COLORS["table_header"],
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
            rowheight=27,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Treeview.Heading",
            background=COLORS["table_header"],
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
            pady=12,
        )

    def _build_layout(self) -> None:
        zone_bar = tk.Frame(self.root, bg=COLORS["bg"], height=5)
        zone_bar.pack(side="top", fill="x")
        for idx, stop_color in enumerate(ZONE_RAMP_COLORS):
            zone_bar.columnconfigure(idx, weight=1)
            tk.Frame(zone_bar, bg=stop_color, height=5).grid(row=0, column=idx, sticky="nsew")

        container = tk.Frame(self.root, bg=COLORS["bg"])
        container.pack(fill="both", expand=True)
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(container, bg=COLORS["bg"], highlightthickness=0, bd=0)
        self.v_scrollbar = ttk.Scrollbar(container, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.v_scrollbar.set)

        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.v_scrollbar.grid(row=0, column=1, sticky="ns")

        self.viewport = tk.Frame(self.canvas, bg=COLORS["bg"])
        self._canvas_window_id = self.canvas.create_window((0, 0), window=self.viewport, anchor="nw")

        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.viewport.bind("<Configure>", self._on_viewport_configure)
        self.root.bind_all("<MouseWheel>", self._on_mousewheel)
        self.root.bind_all("<Button-4>", self._on_mousewheel_linux)
        self.root.bind_all("<Button-5>", self._on_mousewheel_linux)

        self.outer = tk.Frame(self.viewport, bg=COLORS["bg"], padx=18, pady=14)
        self.outer.pack(fill="both", expand=True)

        # Cabecera principal (limpia sin los textos eliminados)
        header = tk.Frame(self.outer, bg=COLORS["bg"])
        header.pack(fill="x", pady=(0, 10))
        header.columnconfigure(0, weight=1)

        header_text = tk.Frame(header, bg=COLORS["bg"])
        header_text.grid(row=0, column=0, sticky="w")

        ttk.Label(header_text, text="Calculated Tip", style="Title.TLabel").pack(anchor="w")
        self.header_subtitle_label = ttk.Label(
            header_text,
            text="Gestión rápida y proporcional por horas trabajadas",
            style="Subtitle.TLabel",
        )
        self.header_subtitle_label.pack(anchor="w", pady=(2, 0))

        self.web_btn = ttk.Button(
            header,
            text="Abrir vista Web",
            style="Small.TButton",
            command=self.open_web_view,
        )
        self.web_btn.grid(row=0, column=1, sticky="e", padx=(8, 0))
        self.header_frame = header

        # Contenedor adaptable (2 columnas en escritorio, 1 columna en tablet/móvil)
        self.columns = tk.Frame(self.outer, bg=COLORS["bg"])
        self.columns.pack(fill="both", expand=True)

        self.left_col = tk.Frame(self.columns, bg=COLORS["bg"])
        self.right_col = tk.Frame(self.columns, bg=COLORS["bg"])

        self._build_general_card(self.left_col)
        self._build_tiers_card(self.left_col)
        self._build_custom_hours_card(self.left_col)
        self._build_actions_bar(self.left_col)

        self._build_results_card(self.right_col)
        self._build_previous_record_card(self.right_col)

    def _build_general_card(self, parent: tk.Widget) -> None:
        card = self._create_card(parent)
        card.pack(fill="x", pady=(0, 10))

        ttk.Label(card, text="1. Datos del bote y responsable", style="CardTitle.TLabel").pack(
            anchor="w", pady=(0, 10)
        )

        self.general_grid = tk.Frame(card, bg=COLORS["card"])
        self.general_grid.pack(fill="x")

        self.lbl_responsable = ttk.Label(self.general_grid, text="Responsable *")
        self.resp_frame = tk.Frame(self.general_grid, bg=COLORS["card"])
        self.resp_buttons: list[tk.Radiobutton] = []

        for name in RESPONSABLES:
            rb = tk.Radiobutton(
                self.resp_frame,
                text=name,
                value=name,
                variable=self.responsable_var,
                indicatoron=False,
                width=10,
                font=("Segoe UI", 9, "bold"),
                bg=COLORS["bg"],
                fg=COLORS["text"],
                selectcolor=COLORS["primary_soft"],
                activebackground=COLORS["table_header"],
                relief="solid",
                bd=1,
                padx=6,
                pady=5,
                cursor="hand2",
            )
            rb.pack(side="left", padx=(0, 6))
            self.resp_buttons.append(rb)

        self.lbl_tip = ttk.Label(self.general_grid, text="Total de propina (€) *")
        self.tip_box = tk.Frame(self.general_grid, bg=COLORS["card"])

        # Contenedor con borde para dar padding interior al inicio del input
        self.tip_input_wrapper = tk.Frame(
            self.tip_box,
            bg="#FFFFFF",
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        self.tip_input_wrapper.pack(side="left", fill="x", expand=True)

        self.tip_entry = tk.Entry(
            self.tip_input_wrapper,
            textvariable=self.tip_var,
            font=("Segoe UI", 11),
            fg=COLORS["placeholder"],
            bg="#FFFFFF",
            relief="flat",
            bd=0,
            highlightthickness=0,
            width=18,
        )
        self.tip_entry.pack(fill="x", expand=True, padx=(12, 8), pady=5)
        self.tip_entry.insert(0, TIP_INPUT_PLACEHOLDER)
        self.tip_entry.bind("<FocusIn>", self._on_tip_focus_in)
        self.tip_entry.bind("<FocusOut>", self._on_tip_focus_out)
        self.tip_entry.bind("<Return>", lambda _event: self.on_calculate(save=True))

        ttk.Label(self.tip_box, text="€", font=("Segoe UI", 11, "bold")).pack(
            side="left", padx=(8, 0)
        )

        self.lbl_period = ttk.Label(self.general_grid, text="Periodo de reparto")
        self.period_combo = ttk.Combobox(
            self.general_grid,
            textvariable=self.period_var,
            values=[opt.label for opt in PERIOD_OPTIONS.values()],
            state="readonly",
            width=24,
        )
        self.period_combo.bind("<<ComboboxSelected>>", self._on_period_changed)

    def _build_tiers_card(self, parent: tk.Widget) -> None:
        card = self._create_card(parent)
        card.pack(fill="x", pady=(0, 10))

        top_row = tk.Frame(card, bg=COLORS["card"])
        top_row.pack(fill="x", pady=(0, 8))

        self.tiers_title_label = ttk.Label(
            top_row, text="2. Empleados por jornada semanal", style="CardTitle.TLabel"
        )
        self.tiers_title_label.pack(side="left")
        ttk.Button(
            top_row,
            text="Restablecer horas",
            style="Small.TButton",
            command=self._reset_standard_hours,
        ).pack(side="right")

        self.tiers_grid = tk.Frame(card, bg=COLORS["card"])
        self.tiers_grid.pack(fill="x")
        self.tiers_grid.columnconfigure(0, weight=2)
        self.tiers_grid.columnconfigure(1, weight=1)
        self.tiers_grid.columnconfigure(2, weight=1)
        self.tiers_grid.columnconfigure(3, weight=1)

        self.tier_headers = ("Jornada", "Personas", "Horas / pers.", "Subtotal")
        self.tier_header_labels: list[ttk.Label] = []
        for col_idx, text in enumerate(self.tier_headers):
            lbl = ttk.Label(
                self.tiers_grid,
                text=text,
                font=("Segoe UI", 9, "bold"),
                foreground=COLORS["muted"],
            )
            lbl.grid(row=0, column=col_idx, sticky="w", padx=(0, 8), pady=(0, 6))
            self.tier_header_labels.append(lbl)

        period_key = self._current_period_key()
        for row_idx, weekly_hours in enumerate(STANDARD_WEEKLY_TIERS, start=1):
            label = f"{weekly_hours}H"
            people_var = tk.StringVar(value="0")
            std_hours = default_period_hours(weekly_hours, period_key)
            hours_var = tk.StringVar(value=format_decimal_es(std_hours, 2, trim_trailing_zeros=True))
            total_hours_var = tk.StringVar(value="0 h (no cuenta)")

            # Todas las jornadas usan exactamente el mismo peso tipográfico (sin bold en 40H)
            title_lbl = ttk.Label(
                self.tiers_grid,
                text=f"Personas de {label} ({weekly_hours} h/sem)",
                font=("Segoe UI", 10),
            )
            title_lbl.grid(row=row_idx, column=0, sticky="w", padx=(0, 8), pady=3)

            tier_row = _TierRowWidgets(
                weekly_hours=weekly_hours,
                label=label,
                title_label=title_lbl,
                people_var=people_var,
                hours_var=hours_var,
                total_hours_var=total_hours_var,
            )
            self._tier_rows[weekly_hours] = tier_row

            spin = ttk.Spinbox(
                self.tiers_grid,
                from_=0,
                to=500,
                textvariable=people_var,
                width=6,
                justify="center",
            )
            spin.grid(row=row_idx, column=1, sticky="w", padx=(0, 8), pady=3)
            spin.bind("<FocusIn>", self._select_all_on_zero)

            hours_entry = ttk.Entry(self.tiers_grid, textvariable=hours_var, width=8, justify="center")
            hours_entry.grid(row=row_idx, column=2, sticky="w", padx=(0, 8), pady=3)
            hours_entry.bind("<KeyRelease>", lambda _e, wh=weekly_hours: self._mark_hours_custom(wh))

            ttk.Label(
                self.tiers_grid,
                textvariable=total_hours_var,
                foreground=COLORS["muted"],
                font=("Segoe UI", 9),
            ).grid(row=row_idx, column=3, sticky="w", pady=3)

            people_var.trace_add("write", lambda *_args, wh=weekly_hours: self._update_tier_preview(wh))
            hours_var.trace_add("write", lambda *_args, wh=weekly_hours: self._update_tier_preview(wh))

    def _build_custom_hours_card(self, parent: tk.Widget) -> None:
        card = self._create_card(parent)
        card.pack(fill="x", pady=(0, 10))

        self.custom_title_label = ttk.Label(
            card,
            text="3. Ajustes por bajas o horas extra (opcional)",
            style="CardTitle.TLabel",
        )
        self.custom_title_label.pack(anchor="w")
        self.custom_subtitle_label = ttk.Label(
            card,
            text="Descuenta horas por bajas/ausencias de una jornada o añade horas extra.",
            style="Muted.TLabel",
        )
        self.custom_subtitle_label.pack(anchor="w", pady=(2, 8))

        mode_frame = tk.Frame(card, bg=COLORS["card"])
        mode_frame.pack(fill="x", pady=(0, 8))

        for mode_value, mode_text in (
            ("reducir", "Reducir horas (baja)"),
            ("sumar", "Añadir extra"),
        ):
            rb = tk.Radiobutton(
                mode_frame,
                text=mode_text,
                value=mode_value,
                variable=self.custom_mode_var,
                command=self._on_custom_mode_changed,
                indicatoron=False,
                font=("Segoe UI", 9, "bold"),
                bg=COLORS["bg"],
                fg=COLORS["text"],
                selectcolor=COLORS["primary_soft"],
                activebackground=COLORS["table_header"],
                relief="solid",
                bd=1,
                padx=8,
                pady=4,
                cursor="hand2",
            )
            rb.pack(side="left", padx=(0, 6))

        self.custom_tier_frame = tk.Frame(card, bg=COLORS["card"])
        self.custom_tier_frame.pack(fill="x", pady=(0, 8))

        ttk.Label(self.custom_tier_frame, text="Jornada:", style="Muted.TLabel").pack(
            side="left", padx=(0, 8)
        )
        self.custom_tier_buttons: list[tk.Radiobutton] = []
        for wh in STANDARD_WEEKLY_TIERS:
            tier_label = f"{wh}H"
            tier_rb = tk.Radiobutton(
                self.custom_tier_frame,
                text=tier_label,
                value=tier_label,
                variable=self.custom_tier_var,
                indicatoron=False,
                width=5,
                font=("Segoe UI", 9, "bold"),
                bg=COLORS["bg"],
                fg=COLORS["text"],
                selectcolor=COLORS["primary_soft"],
                activebackground=COLORS["table_header"],
                relief="solid",
                bd=1,
                padx=6,
                pady=3,
                cursor="hand2",
            )
            tier_rb.pack(side="left", padx=(0, 6))
            self.custom_tier_buttons.append(tier_rb)

        self.custom_form = tk.Frame(card, bg=COLORS["card"])
        self.custom_form.pack(fill="x")

        self.lbl_custom_people = ttk.Label(self.custom_form, text="Pers.", style="Muted.TLabel")
        self.lbl_custom_hours = ttk.Label(
            self.custom_form, text="Hrs a reducir", style="Muted.TLabel"
        )
        self.lbl_custom_note = ttk.Label(self.custom_form, text="Motivo (opc.)", style="Muted.TLabel")

        self.custom_people_spin = ttk.Spinbox(
            self.custom_form, from_=1, to=100, textvariable=self.custom_people_var, width=5
        )
        self.custom_hours_entry = ttk.Entry(
            self.custom_form, textvariable=self.custom_hours_var, width=8
        )
        self.custom_note_entry = ttk.Entry(
            self.custom_form, textvariable=self.custom_label_var, width=12
        )
        self.btn_add_custom = ttk.Button(
            self.custom_form,
            text="+ Aplicar",
            style="Small.TButton",
            command=self._add_custom_entry,
        )

        list_frame = tk.Frame(card, bg=COLORS["card"])
        list_frame.pack(fill="x", pady=(8, 0))

        self.custom_listbox = tk.Listbox(
            list_frame,
            height=2,
            font=("Segoe UI", 9),
            bg=COLORS["card_alt"],
            fg=COLORS["text"],
            selectbackground=COLORS["primary"],
            selectforeground="#FFFFFF",
            relief="solid",
            bd=1,
            highlightthickness=0,
            exportselection=False,
        )
        self.custom_listbox.pack(side="left", fill="x", expand=True)
        self.custom_listbox.bind("<Delete>", lambda _e: self._remove_selected_custom())

        self.btn_remove_custom = ttk.Button(
            list_frame,
            text="Quitar",
            style="Small.TButton",
            command=self._remove_selected_custom,
            state="disabled",
        )
        self.btn_remove_custom.pack(side="left", padx=(8, 0), anchor="n")

    def _build_actions_bar(self, parent: tk.Widget) -> None:
        self.actions_bar = tk.Frame(parent, bg=COLORS["bg"])
        self.actions_bar.pack(fill="x", pady=(2, 0))

        self.btn_save = ttk.Button(
            self.actions_bar,
            text="Calcular y guardar",
            style="Primary.TButton",
            command=lambda: self.on_calculate(save=True),
        )
        self.btn_preview = ttk.Button(
            self.actions_bar,
            text="Previsualizar",
            style="Secondary.TButton",
            command=lambda: self.on_calculate(save=False),
        )
        self.btn_clear = ttk.Button(
            self.actions_bar,
            text="Limpiar campos",
            style="Secondary.TButton",
            command=self.clear_form,
        )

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

        # KPIs adaptables (1x4 en desktop/tablet, 2x2 en móvil)
        self.kpi_grid = tk.Frame(card, bg=COLORS["card"])
        self.kpi_grid.pack(fill="x", pady=(0, 10))

        self.kpi_boxes: list[tk.Frame] = []
        kpis = (
            ("Bote total", self.kpi_total_var),
            ("Horas equipo", self.kpi_hours_var),
            ("Valor / hora", self.kpi_rate_var),
            ("Personas", self.kpi_people_var),
        )
        for caption, var in kpis:
            box = tk.Frame(
                self.kpi_grid,
                bg=COLORS["card_alt"],
                highlightbackground=COLORS["border"],
                highlightthickness=1,
                padx=8,
                pady=6,
            )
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
            self.kpi_boxes.append(box)

        cols = ("grupo", "personas", "horas", "por_persona", "subtotal")
        self.results_tree = ttk.Treeview(card, columns=cols, show="headings", height=5)
        self.results_tree.heading("grupo", text="Jornada")
        self.results_tree.heading("personas", text="Pers.")
        self.results_tree.heading("horas", text="Horas/pers.")
        self.results_tree.heading("por_persona", text="Propina c/u")
        self.results_tree.heading("subtotal", text="Total grupo")

        self.results_tree.column("grupo", width=185, minwidth=68, anchor="w", stretch=False)
        self.results_tree.column("personas", width=44, minwidth=34, anchor="center", stretch=False)
        self.results_tree.column("horas", width=72, minwidth=50, anchor="center", stretch=False)
        self.results_tree.column("por_persona", width=80, minwidth=56, anchor="e", stretch=False)
        self.results_tree.column("subtotal", width=82, minwidth=56, anchor="e", stretch=False)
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

        # Tabla superior de metadatos (Responsable | Total | Fecha)
        self.prev_meta_table = tk.Frame(
            self.prev_details_frame,
            bg=COLORS["border"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        self.prev_meta_table.pack(fill="x", pady=(0, 8))
        for col_idx in range(3):
            self.prev_meta_table.columnconfigure(col_idx, weight=1, uniform="meta")

        meta_columns = (
            ("Responsable", self.prev_resp_var, "normal"),
            ("Total del bote", self.prev_total_var, "bold"),
            ("Fecha y hora", self.prev_date_var, "normal"),
        )
        for col_idx, (header_text, value_var, weight) in enumerate(meta_columns):
            pad_left = 0 if col_idx == 0 else 1
            header_cell = tk.Label(
                self.prev_meta_table,
                text=header_text,
                bg=COLORS["table_header"],
                fg=COLORS["text"],
                font=("Segoe UI", 8, "bold"),
                anchor="w",
                padx=6,
                pady=4,
            )
            header_cell.grid(row=0, column=col_idx, sticky="nsew", padx=(pad_left, 0))

            value_cell = tk.Label(
                self.prev_meta_table,
                textvariable=value_var,
                bg="#FFFFFF",
                fg=COLORS["text"],
                font=("Segoe UI", 9, weight),
                anchor="w",
                padx=6,
                pady=6,
            )
            value_cell.grid(row=1, column=col_idx, sticky="nsew", padx=(pad_left, 0), pady=(1, 0))

        # Tabla inferior de desglose guardado por jornada
        prev_cols = ("jornada", "personas", "horas", "por_persona", "subtotal")
        self.prev_tree = ttk.Treeview(
            self.prev_details_frame,
            columns=prev_cols,
            show="headings",
            height=4,
        )
        self.prev_tree.heading("jornada", text="Jornada")
        self.prev_tree.heading("personas", text="Pers.")
        self.prev_tree.heading("horas", text="Horas/pers.")
        self.prev_tree.heading("por_persona", text="Propina c/u")
        self.prev_tree.heading("subtotal", text="Total grupo")

        self.prev_tree.column("jornada", width=185, minwidth=68, anchor="w", stretch=False)
        self.prev_tree.column("personas", width=44, minwidth=34, anchor="center", stretch=False)
        self.prev_tree.column("horas", width=72, minwidth=50, anchor="center", stretch=False)
        self.prev_tree.column("por_persona", width=80, minwidth=56, anchor="e", stretch=False)
        self.prev_tree.column("subtotal", width=82, minwidth=56, anchor="e", stretch=False)
        self.prev_tree.pack(fill="x")

    # --- Lógica responsive y scroll ---

    def _on_canvas_configure(self, event: tk.Event) -> None:
        if event.width <= 1:
            return
        self.canvas.itemconfigure(self._canvas_window_id, width=event.width)
        if abs(event.width - self._last_canvas_width) >= 4:
            self._last_canvas_width = event.width
            self._apply_responsive_layout(event.width)
        self._update_scrollbar_visibility()

    def _on_viewport_configure(self, _event: tk.Event) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self._update_scrollbar_visibility()

    def _update_scrollbar_visibility(self) -> None:
        content_h = self.viewport.winfo_reqheight()
        canvas_h = self.canvas.winfo_height()
        if content_h > canvas_h and canvas_h > 1:
            self.v_scrollbar.grid(row=0, column=1, sticky="ns")
        else:
            self.v_scrollbar.grid_remove()

    def _on_mousewheel(self, event: tk.Event) -> None:
        if self.viewport.winfo_reqheight() > self.canvas.winfo_height():
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _on_mousewheel_linux(self, event: tk.Event) -> None:
        if self.viewport.winfo_reqheight() <= self.canvas.winfo_height():
            return
        if event.num == 4:
            self.canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self.canvas.yview_scroll(1, "units")

    def _apply_responsive_layout(self, width: int) -> None:
        if width >= DESKTOP_MIN_WIDTH:
            mode = "desktop"
        elif width >= TABLET_MIN_WIDTH:
            mode = "tablet"
        else:
            mode = "mobile"

        self._resize_tree_columns(width, mode)
        wrap_w = max((width // 2 - 70) if mode == "desktop" else (width - 60), 240)
        self.custom_title_label.configure(wraplength=wrap_w)
        self.custom_subtitle_label.configure(wraplength=wrap_w)
        self.header_subtitle_label.configure(wraplength=max(width - 40, 220))

        if mode == self._layout_mode:
            return
        self._layout_mode = mode

        self.web_btn.grid_forget()
        if mode == "mobile":
            self.web_btn.grid(row=1, column=0, sticky="w", pady=(6, 0), padx=0)
        else:
            self.web_btn.grid(row=0, column=1, sticky="e", padx=(8, 0), pady=0)

        # Reorganiza columnas principales
        self.left_col.grid_forget()
        self.right_col.grid_forget()

        if mode == "desktop":
            self.outer.configure(padx=18, pady=14)
            self.columns.columnconfigure(0, weight=1, uniform="col", minsize=0)
            self.columns.columnconfigure(1, weight=1, uniform="col", minsize=0)
            self.columns.rowconfigure(0, weight=1)
            self.columns.rowconfigure(1, weight=0)
            self.left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=0)
            self.right_col.grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=0)
        else:
            pad_xy = 10 if mode == "mobile" else 16
            self.outer.configure(padx=pad_xy, pady=pad_xy)
            self.columns.columnconfigure(0, weight=1, uniform="", minsize=0)
            self.columns.columnconfigure(1, weight=0, uniform="", minsize=0)
            self.columns.rowconfigure(0, weight=0)
            self.columns.rowconfigure(1, weight=1)
            self.left_col.grid(row=0, column=0, sticky="nsew", padx=0, pady=(0, 12))
            self.right_col.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)

        self._relayout_general_card(mode)
        self._relayout_tiers_labels(mode)
        self._relayout_custom_form(mode)
        self._relayout_kpis(mode)
        self._relayout_actions_bar(mode)

    def _relayout_general_card(self, mode: str) -> None:
        for widget in (
            self.lbl_responsable,
            self.resp_frame,
            self.lbl_tip,
            self.tip_box,
            self.lbl_period,
            self.period_combo,
        ):
            widget.grid_forget()

        if mode == "mobile":
            self.general_grid.columnconfigure(0, weight=1, minsize=0)
            self.general_grid.columnconfigure(1, weight=0, minsize=0)
            for rb in self.resp_buttons:
                rb.configure(width=8)
            self.lbl_responsable.grid(row=0, column=0, sticky="w", pady=(0, 4))
            self.resp_frame.grid(row=1, column=0, sticky="w", pady=(0, 10))
            self.lbl_tip.grid(row=2, column=0, sticky="w", pady=(0, 4))
            self.tip_box.grid(row=3, column=0, sticky="ew", pady=(0, 10))
            self.lbl_period.grid(row=4, column=0, sticky="w", pady=(0, 4))
            self.period_combo.grid(row=5, column=0, sticky="ew")
        else:
            self.general_grid.columnconfigure(0, weight=0, minsize=155)
            self.general_grid.columnconfigure(1, weight=1, minsize=0)
            for rb in self.resp_buttons:
                rb.configure(width=10)
            self.lbl_responsable.grid(row=0, column=0, sticky="w", pady=(0, 8))
            self.resp_frame.grid(row=0, column=1, sticky="w", pady=(0, 8))
            self.lbl_tip.grid(row=1, column=0, sticky="w", pady=(0, 8))
            self.tip_box.grid(row=1, column=1, sticky="ew", pady=(0, 8))
            self.lbl_period.grid(row=2, column=0, sticky="w")
            self.period_combo.grid(row=2, column=1, sticky="ew")

    def _relayout_tiers_labels(self, mode: str) -> None:
        compact = mode == "mobile"
        self.tiers_title_label.configure(
            text="2. Jornadas" if compact else "2. Empleados por jornada semanal"
        )
        headers = (
            ("Jornada", "Pers.", "Horas", "Subtotal")
            if compact
            else ("Jornada", "Personas", "Horas / pers.", "Subtotal")
        )
        for lbl, text in zip(self.tier_header_labels, headers):
            lbl.configure(text=text)

        for weekly_hours, row in self._tier_rows.items():
            text = (
                f"{row.label} ({weekly_hours}h)"
                if compact
                else f"Personas de {row.label} ({weekly_hours} h/sem)"
            )
            row.title_label.configure(text=text)

    def _relayout_custom_form(self, mode: str) -> None:
        for widget in (
            self.lbl_custom_people,
            self.lbl_custom_hours,
            self.lbl_custom_note,
            self.custom_people_spin,
            self.custom_hours_entry,
            self.custom_note_entry,
            self.btn_add_custom,
        ):
            widget.grid_forget()

        for col_idx in range(4):
            self.custom_form.columnconfigure(col_idx, weight=0, minsize=0)

        if mode == "mobile":
            self.custom_form.columnconfigure(0, weight=1)
            self.custom_form.columnconfigure(1, weight=2)
            self.custom_form.columnconfigure(2, weight=0)

            self.lbl_custom_people.grid(row=0, column=0, sticky="w")
            self.lbl_custom_hours.grid(row=0, column=1, columnspan=2, sticky="w", padx=(6, 0))

            self.custom_people_spin.grid(row=1, column=0, sticky="ew", pady=(2, 6))
            self.custom_hours_entry.grid(
                row=1, column=1, columnspan=2, sticky="ew", padx=(6, 0), pady=(2, 6)
            )

            self.lbl_custom_note.grid(row=2, column=0, columnspan=2, sticky="w")
            self.custom_note_entry.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(2, 0))
            self.btn_add_custom.grid(row=3, column=2, sticky="ew", padx=(6, 0), pady=(2, 0))
        else:
            self.custom_form.columnconfigure(0, weight=0)
            self.custom_form.columnconfigure(1, weight=1)
            self.custom_form.columnconfigure(2, weight=2)
            self.custom_form.columnconfigure(3, weight=0)

            self.lbl_custom_people.grid(row=0, column=0, sticky="w")
            self.lbl_custom_hours.grid(row=0, column=1, sticky="w", padx=(6, 0))
            self.lbl_custom_note.grid(row=0, column=2, sticky="w", padx=(6, 0))

            self.custom_people_spin.grid(row=1, column=0, sticky="ew", pady=(2, 0))
            self.custom_hours_entry.grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=(2, 0))
            self.custom_note_entry.grid(row=1, column=2, sticky="ew", padx=(6, 0), pady=(2, 0))
            self.btn_add_custom.grid(row=1, column=3, padx=(6, 0), pady=(2, 0))

    def _relayout_kpis(self, mode: str) -> None:
        for box in self.kpi_boxes:
            box.grid_forget()

        if mode == "mobile":
            for idx in range(4):
                self.kpi_grid.columnconfigure(idx, weight=0, uniform="")
            self.kpi_grid.columnconfigure(0, weight=1, uniform="kpi")
            self.kpi_grid.columnconfigure(1, weight=1, uniform="kpi")
            for idx, box in enumerate(self.kpi_boxes):
                r, c = divmod(idx, 2)
                box.grid(
                    row=r,
                    column=c,
                    sticky="ew",
                    padx=(0 if c == 0 else 4, 0),
                    pady=(0 if r == 0 else 4, 0),
                )
        else:
            for idx in range(4):
                self.kpi_grid.columnconfigure(idx, weight=1, uniform="kpi")
            for idx, box in enumerate(self.kpi_boxes):
                box.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 4, 0), pady=0)

    def _relayout_actions_bar(self, mode: str) -> None:
        for btn in (self.btn_save, self.btn_preview, self.btn_clear):
            btn.grid_forget()

        if mode == "mobile":
            self.actions_bar.columnconfigure(0, weight=1)
            self.actions_bar.columnconfigure(1, weight=1)
            self.actions_bar.columnconfigure(2, weight=0)
            self.btn_save.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
            self.btn_preview.grid(row=1, column=0, sticky="ew", padx=(0, 4))
            self.btn_clear.grid(row=1, column=1, sticky="ew", padx=(4, 0))
        else:
            self.actions_bar.columnconfigure(0, weight=0)
            self.actions_bar.columnconfigure(1, weight=0)
            self.actions_bar.columnconfigure(2, weight=1)
            self.btn_save.grid(row=0, column=0, sticky="w", padx=(0, 8), pady=0)
            self.btn_preview.grid(row=0, column=1, sticky="w", pady=0)
            self.btn_clear.grid(row=0, column=2, sticky="e", pady=0)

    def _resize_tree_columns(self, window_width: int, mode: str) -> None:
        available = max(window_width // 2 - 84, 260) if mode == "desktop" else max(window_width - 76, 244)
        base_ratios = {
            "personas": 0.09,
            "horas": 0.15,
            "por_persona": 0.17,
            "subtotal": 0.18,
        }
        first_min_ratio = 0.41
        for tree, first_col in ((self.results_tree, "grupo"), (self.prev_tree, "jornada")):
            other_widths = {
                col: max(int(available * ratio), 34)
                for col, ratio in base_ratios.items()
            }
            first_width = max(available - sum(other_widths.values()), int(available * first_min_ratio), 68)

            # Si alguna etiqueta excede ligeramente, cede margen hasta un máximo seguro
            labels = [
                str(state["full"])
                for state in self._tree_marquee_state.get(tree, {}).values()
            ]
            if labels:
                needed = max(self._tree_measure_font.measure(txt) + 16 for txt in labels)
                max_first = int(available * 0.48)
                if needed > first_width and available >= 360:
                    first_width = min(needed, max_first)
                    remaining = max(available - first_width, 160)
                    total_other_ratio = sum(base_ratios.values())
                    for col, ratio in base_ratios.items():
                        other_widths[col] = max(int(remaining * (ratio / total_other_ratio)), 34)

            tree.column(first_col, width=first_width)
            for col, col_w in other_widths.items():
                tree.column(col, width=col_w)
            tree.configure(displaycolumns="#all")

            # Si ahora cabe completo tras ampliar la ventana, restaura el texto íntegro
            for item_id, state in self._tree_marquee_state.get(tree, {}).items():
                full_text = str(state["full"])
                if self._tree_label_fits(full_text, first_width):
                    state["offset"] = 0
                    state["pause"] = 10
                    if tree.exists(item_id):
                        tree.set(item_id, first_col, full_text)

        self._ensure_marquee_loop()

    def _tree_label_fits(self, text: str, col_width: int) -> bool:
        return self._tree_measure_font.measure(text) <= max(col_width - 14, 24)

    def _register_tree_labels(self, tree: ttk.Treeview, first_col: str) -> None:
        state_map: dict[str, dict[str, int | str]] = {}
        for item_id in tree.get_children():
            values = tree.item(item_id, "values")
            if values:
                state_map[item_id] = {"full": str(values[0]), "offset": 0, "pause": 10}
        self._tree_marquee_state[tree] = state_map

        width = self._last_canvas_width or max(self.root.winfo_width(), 1080)
        mode = self._layout_mode or "desktop"
        self._resize_tree_columns(width, mode)
        self._ensure_marquee_loop()

    def _ensure_marquee_loop(self) -> None:
        if self._marquee_after_id is not None:
            return
        if any(self._tree_marquee_state.values()):
            self._marquee_after_id = self.root.after(180, self._tick_tree_marquee)

    def _tick_tree_marquee(self) -> None:
        self._marquee_after_id = None
        try:
            if not self.root.winfo_exists():
                return
        except tk.TclError:
            return

        has_overflow = False
        separator = "   •   "
        for tree, first_col in ((self.results_tree, "grupo"), (self.prev_tree, "jornada")):
            state_map = self._tree_marquee_state.get(tree)
            if not state_map:
                continue
            col_width = int(tree.column(first_col, "width"))
            for item_id in tree.get_children():
                state = state_map.get(item_id)
                if not state:
                    continue
                full_text = str(state["full"])
                if self._tree_label_fits(full_text, col_width):
                    if str(tree.set(item_id, first_col)) != full_text:
                        tree.set(item_id, first_col, full_text)
                    state["offset"] = 0
                    state["pause"] = 10
                    continue

                has_overflow = True
                pause = int(state["pause"])
                if pause > 0:
                    state["pause"] = pause - 1
                    continue

                loop_text = f"{full_text}{separator}{full_text}"
                offset = int(state["offset"]) + 1
                cycle_len = len(full_text) + len(separator)
                if offset >= cycle_len:
                    state["offset"] = 0
                    state["pause"] = 10
                    tree.set(item_id, first_col, full_text)
                else:
                    state["offset"] = offset
                    tree.set(item_id, first_col, loop_text[offset:])

        if has_overflow:
            self._marquee_after_id = self.root.after(180, self._tick_tree_marquee)

    # --- Eventos e interacción ---

    def _current_period_key(self) -> str:
        return self._period_label_to_key.get(self.period_var.get(), DEFAULT_PERIOD_KEY)

    def _select_all_on_zero(self, event: tk.Event) -> None:
        widget = event.widget
        if isinstance(widget, tk.Entry) and widget.get().strip() == "0":
            self.root.after_idle(lambda: widget.selection_range(0, tk.END))

    def _on_tip_focus_in(self, _event: tk.Event) -> None:
        self.tip_input_wrapper.config(highlightbackground=COLORS["primary"])
        if self._tip_placeholder_active:
            self.tip_entry.delete(0, tk.END)
            self.tip_entry.config(fg=COLORS["text"])
            self._tip_placeholder_active = False

    def _on_tip_focus_out(self, _event: tk.Event) -> None:
        self.tip_input_wrapper.config(highlightbackground=COLORS["border"])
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
        """Restablece personas a 0 y horas al estándar del periodo seleccionado."""
        period_key = self._current_period_key()
        self._syncing_hours = True
        try:
            for weekly_hours, row in self._tier_rows.items():
                row.people_var.set("0")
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

    def _on_custom_mode_changed(self) -> None:
        if not hasattr(self, "custom_tier_frame"):
            return
        is_reduce = self.custom_mode_var.get() == "reducir"
        if is_reduce:
            self.lbl_custom_hours.configure(text="Hrs a reducir")
            self.btn_add_custom.configure(text="+ Aplicar")
            if not self.custom_tier_frame.winfo_manager():
                self.custom_tier_frame.pack(fill="x", pady=(0, 8), before=self.custom_form)
        else:
            self.lbl_custom_hours.configure(text="Horas extra")
            self.btn_add_custom.configure(text="+ Añadir")
            self.custom_tier_frame.pack_forget()

    def _collect_base_tier_groups(self) -> list[EmployeeGroupInput]:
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
        return groups

    def _add_custom_entry(self) -> None:
        mode = self.custom_mode_var.get()
        try:
            people = parse_people_count(self.custom_people_var.get(), "Personas (ajuste)")
            if people <= 0:
                raise ValidationError("La cantidad de personas en el ajuste debe ser al menos 1.")
            hours_field = "Horas a reducir" if mode == "reducir" else "Horas extra"
            hours = parse_decimal_input(self.custom_hours_var.get(), hours_field)

            note = self.custom_label_var.get().strip()
            target_tier = self.custom_tier_var.get().strip() if mode == "reducir" else None
            entry = HourAdjustmentInput(
                mode=mode,
                people_count=people,
                hours=hours,
                label=note,
                target_tier=target_tier,
            )

            # Verifica de inmediato que la reducción encaja con los grupos actuales
            base_groups = self._collect_base_tier_groups()
            resolve_effective_groups(base_groups, [*self._custom_entries, entry])
        except ValidationError as exc:
            messagebox.showwarning("Dato inválido", str(exc), parent=self.root)
            return

        self._custom_entries.append(entry)
        note_text = f" ({entry.label})" if entry.label else ""
        if entry.mode == "reducir":
            display = (
                f"{entry.target_tier}: -{format_hours(entry.hours)} × "
                f"{entry.people_count} pers.{note_text}"
            )
        else:
            sum_name = entry.label or "Horas extra"
            display = f"{sum_name}: +{format_hours(entry.hours)} × {entry.people_count} pers."

        self.custom_listbox.insert(tk.END, display)
        last_idx = self.custom_listbox.size() - 1
        self.custom_listbox.selection_clear(0, tk.END)
        self.custom_listbox.selection_set(last_idx)
        self.custom_listbox.activate(last_idx)
        self.btn_remove_custom.configure(state="normal")

        self.custom_label_var.set("")
        self.custom_people_var.set("1")
        self.custom_hours_var.set("")

    def open_web_view(self, open_browser: bool = True, show_info: bool = True) -> str:
        """Inicia el servidor web local en segundo plano y abre la vista web responsive."""
        if self._web_server is None:
            try:
                server = create_web_server(host="0.0.0.0", port=8000, storage=self.storage)
            except OSError:
                server = create_web_server(host="0.0.0.0", port=0, storage=self.storage)

            self._web_server = server
            port = server.server_address[1]
            self._web_url = f"http://127.0.0.1:{port}"
            lan_ip = get_local_ip()
            self._web_lan_url = f"http://{lan_ip}:{port}" if lan_ip != "127.0.0.1" else self._web_url

            self._web_thread = threading.Thread(target=server.serve_forever, daemon=True)
            self._web_thread.start()
            self.web_btn.configure(text="Vista Web activa")

        if open_browser:
            webbrowser.open(self._web_url)

        if show_info:
            msg = f"Vista Web activa en este equipo:\n{self._web_url}"
            if self._web_lan_url != self._web_url:
                msg += f"\n\nMóvil / Tablet (misma red Wi-Fi):\n{self._web_lan_url}"
            messagebox.showinfo("Vista Web", msg, parent=self.root)

        return self._web_url

    def _on_close(self) -> None:
        if self._web_server is not None:
            try:
                self._web_server.shutdown()
                self._web_server.server_close()
            except Exception:
                pass
            self._web_server = None
        self.root.destroy()

    def _remove_selected_custom(self) -> None:
        if not self._custom_entries:
            self.btn_remove_custom.configure(state="disabled")
            return

        selection = self.custom_listbox.curselection()
        idx = int(selection[0]) if selection else len(self._custom_entries) - 1
        self.custom_listbox.delete(idx)
        del self._custom_entries[idx]

        remaining = self.custom_listbox.size()
        if remaining > 0:
            next_idx = min(idx, remaining - 1)
            self.custom_listbox.selection_clear(0, tk.END)
            self.custom_listbox.selection_set(next_idx)
            self.custom_listbox.activate(next_idx)
        else:
            self.btn_remove_custom.configure(state="disabled")

    def _collect_groups(self) -> list[EmployeeGroupInput]:
        base_groups = self._collect_base_tier_groups()
        return resolve_effective_groups(base_groups, self._custom_entries)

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

        self._register_tree_labels(self.results_tree, "grupo")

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

        for item_id in self.prev_tree.get_children():
            self.prev_tree.delete(item_id)

        for row_values in parse_saved_breakdown_rows(record):
            self.prev_tree.insert("", tk.END, values=row_values)

        self.prev_details_frame.pack(fill="x")
        self._register_tree_labels(self.prev_tree, "jornada")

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
        self._reset_standard_hours()

        self._custom_entries.clear()
        self.custom_listbox.delete(0, tk.END)
        self.btn_remove_custom.configure(state="disabled")
        self.custom_mode_var.set("reducir")
        self.custom_tier_var.set("40H")
        self._on_custom_mode_changed()
        self.custom_label_var.set("")
        self.custom_people_var.set("1")
        self.custom_hours_var.set("")

    def open_web_view(self, open_browser: bool = True, show_info: bool = True) -> str:
        """Inicia el servidor web local en segundo plano y abre la vista web responsive."""
        if self._web_server is None:
            try:
                server = create_web_server(host="0.0.0.0", port=8000, storage=self.storage)
            except OSError:
                server = create_web_server(host="0.0.0.0", port=0, storage=self.storage)

            self._web_server = server
            port = server.server_address[1]
            self._web_url = f"http://127.0.0.1:{port}"
            lan_ip = get_local_ip()
            self._web_lan_url = f"http://{lan_ip}:{port}" if lan_ip != "127.0.0.1" else self._web_url

            self._web_thread = threading.Thread(target=server.serve_forever, daemon=True)
            self._web_thread.start()
            self.web_btn.configure(text="Vista Web activa")

        if open_browser:
            webbrowser.open(self._web_url)

        if show_info:
            msg = f"Vista Web activa en este equipo:\n{self._web_url}"
            if self._web_lan_url != self._web_url:
                msg += f"\n\nMóvil / Tablet (misma red Wi-Fi):\n{self._web_lan_url}"
            messagebox.showinfo("Vista Web", msg, parent=self.root)

        return self._web_url

    def _on_close(self) -> None:
        if self._web_server is not None:
            try:
                self._web_server.shutdown()
                self._web_server.server_close()
            except Exception:
                pass
            self._web_server = None
        self.root.destroy()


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
