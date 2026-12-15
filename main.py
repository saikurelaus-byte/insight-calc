import flet as ft
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def round_money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def main(page: ft.Page):
    page.title = "INSIGHT - MRP Calculator"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.scroll = ft.ScrollMode.AUTO
    page.padding = 20
    page.safe_area = True

    # --- Locked INSIGHT Settings ---
    COMPANY_NAME = "INSIGHT"
    FACTOR = Decimal("1.14")
    DISCOUNT_PERCENT = Decimal("48")
    DISCOUNT_MULTIPLIER = Decimal("1") - (DISCOUNT_PERCENT / Decimal("100"))
    STEP_BY_STEP_ROUNDING = False

    state = {
        "last_final_raw": "0.00",
        "current_snapshot": None,
        "pending_signature": None,
        "last_logged_signature": None,
    }

    # --- UI Elements ---
    status_text = ft.Text("", size=13, color=ft.Colors.RED_700, weight=ft.FontWeight.W_500)

    mrp_input = ft.TextField(
        label="Enter MRP (₹)",
        keyboard_type=ft.KeyboardType.NUMBER,
        text_align=ft.TextAlign.RIGHT,
        text_size=22,
        autofocus=True,
        border_radius=10,
    )

    tax_group = ft.RadioGroup(
        value="1.00",
        content=ft.Row(
            [
                ft.Radio(value="1.00", label="No Tax"),
                ft.Radio(value="1.05", label="5% GST"),
                ft.Radio(value="1.18", label="18% GST"),
            ],
            alignment=ft.MainAxisAlignment.SPACE_AROUND,
        ),
    )

    after_factor_val = ft.Text("₹ 0.00", size=16)
    base_val = ft.Text("₹ 0.00", size=16)
    gst_val = ft.Text("₹ 0.00", size=16)
    final_val = ft.Text("₹ 0.00", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_700)

    history_column = ft.Column(spacing=6)

    def get_tax_short(val: str) -> str:
        return {"1.00": "0%", "1.05": "5%", "1.18": "18%"}.get(val, "0%")

    def set_zeros():
        after_factor_val.value = "₹ 0.00"
        base_val.value = "₹ 0.00"
        gst_val.value = "₹ 0.00"
        final_val.value = "₹ 0.00"
        state["last_final_raw"] = "0.00"
        state["current_snapshot"] = None
        state["pending_signature"] = None

    def calculate(e=None):
        raw = (mrp_input.value or "").strip().replace(",", "")
        if raw in ("", "."):
            set_zeros()
            status_text.value = ""
            page.update()
            return

        try:
            mrp = Decimal(raw)
            tax_val = tax_group.value or "1.00"
            tax_divisor = Decimal(tax_val)
        except InvalidOperation:
            set_zeros()
            status_text.color = ft.Colors.RED_700
            status_text.value = "Invalid MRP format."
            page.update()
            return

        if not mrp.is_finite() or mrp < 0:
            set_zeros()
            status_text.color = ft.Colors.RED_700
            status_text.value = "Enter a valid positive MRP."
            page.update()
            return

        if STEP_BY_STEP_ROUNDING:
            after_factor = round_money(mrp / FACTOR)
            base_amount = round_money(after_factor * DISCOUNT_MULTIPLIER)
            final_amount = round_money(base_amount / tax_divisor)
        else:
            after_factor = mrp / FACTOR
            base_amount = after_factor * DISCOUNT_MULTIPLIER
            final_amount = base_amount / tax_divisor

        after_factor_r = round_money(after_factor)
        base_r = round_money(base_amount)
        final_r = round_money(final_amount)
        gst_r = base_r - final_r

        state["last_final_raw"] = f"{final_r:.2f}"
        tax_short = get_tax_short(tax_val)

        if mrp > 0:
            state["current_snapshot"] = (
                f"{round_money(mrp):,.2f}",
                tax_short,
                f"{base_r:,.2f}",
                f"{final_r:,.2f}",
                state["last_final_raw"],
            )
            state["pending_signature"] = (mrp, tax_short)
        else:
            state["current_snapshot"] = None
            state["pending_signature"] = None

        after_factor_val.value = f"₹ {after_factor_r:,.2f}"
        base_val.value = f"₹ {base_r:,.2f}"
        gst_val.value = f"₹ {gst_r:,.2f}"
        final_val.value = f"₹ {final_r:,.2f}"
        status_text.value = ""
        page.update()

    def copy_text(val: str, msg: str):
        page.set_clipboard(val)
        status_text.value = msg
        status_text.color = ft.Colors.GREEN_700
        page.update()

    def log_item(e=None):
        snap = state["current_snapshot"]
        if snap and state["pending_signature"] != state["last_logged_signature"]:
            mrp_disp, tax_short, base_disp, final_disp, raw_final = snap
            row = ft.Container(
                padding=10,
                border_radius=8,
                bgcolor=ft.Colors.GREY_100,
                on_click=lambda _, v=raw_final: copy_text(v, f"Copied {v} from history."),
                content=ft.Row(
                    [
                        ft.Text(f"MRP: ₹{mrp_disp} ({tax_short})", size=13),
                        ft.Text(f"₹{final_disp}", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_700),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
            )
            history_column.controls.insert(0, row)
            if len(history_column.controls) > 25:
                history_column.controls.pop()
            state["last_logged_signature"] = state["pending_signature"]
            status_text.value = "Logged to history."
            status_text.color = ft.Colors.GREEN_700
        mrp_input.focus()
        page.update()

    def clear_mrp(e):
        mrp_input.value = ""
        set_zeros()
        status_text.value = ""
        mrp_input.focus()
        page.update()

    def clear_history(e):
        history_column.controls.clear()
        state["last_logged_signature"] = None
        page.update()

    mrp_input.on_change = calculate
    mrp_input.on_submit = log_item
    tax_group.on_change = calculate

    page.add(
        ft.Text(
            f"{COMPANY_NAME}  |  (MRP ÷ {FACTOR}) − {DISCOUNT_PERCENT}%",
            size=14,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.GREY_700,
        ),
        mrp_input,
        ft.Container(
            content=tax_group,
            border=ft.border.all(1, ft.Colors.GREY_300),
            border_radius=10,
            padding=5,
        ),
        ft.Container(
            padding=15,
            border_radius=10,
            bgcolor=ft.Colors.BLUE_50,
            content=ft.Column(
                [
                    ft.Row([ft.Text(f"After ÷ {FACTOR}:"), after_factor_val], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ft.Row([ft.Text(f"Base (− {DISCOUNT_PERCENT}%):"), base_val], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ft.Row([ft.Text("GST Component:"), gst_val], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ft.Divider(),
                    ft.Row([ft.Text("Final Amount:", size=18, weight=ft.FontWeight.BOLD), final_val], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ]
            ),
        ),
        status_text,
        ft.Row(
            [
                ft.ElevatedButton("Copy Final", expand=2, on_click=lambda _: copy_text(state["last_final_raw"], f"Copied {state['last_final_raw']}")),
                ft.OutlinedButton("Log", expand=1, on_click=log_item),
                ft.OutlinedButton("Clear", expand=1, on_click=clear_mrp),
            ]
        ),
        ft.Divider(),
        ft.Row(
            [
                ft.Text("Recent Items (Tap to copy)", weight=ft.FontWeight.BOLD),
                ft.TextButton("Clear History", on_click=clear_history),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        history_column,
    )


ft.app(target=main)

