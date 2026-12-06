from datetime import datetime
import flet as ft
from backend import (
    add_leave,
    add_or_update_device,
    add_or_update_employee,
    build_daily_summary,
    delete_device,
    delete_leave,
    export_summary_to_csv,
    get_attendance_records,
    get_devices,
    get_employees,
    get_leaves,
    init_db,
    pull_attendance_from_device,
    pull_from_all_devices,
)

# لوحة ألوان تقنية حديثة (Modern Dark Tech Palette)
BG_DARK = "#0B1120"
SURFACE_CARD = "#111827"
SURFACE_ELEVATED = "#1E293B"
BORDER_SUBTLE = "#263248"
ACCENT_CYAN = "#06B6D4"
ACCENT_BLUE = "#3B82F6"
ACCENT_GREEN = "#10B981"
ACCENT_AMBER = "#F59E0B"
ACCENT_RED = "#EF4444"
TEXT_PRIMARY = "#F8FAFC"
TEXT_MUTED = "#94A3B8"


def tech_card(content_control: ft.Control, border_color: str = BORDER_SUBTLE) -> ft.Container:
    return ft.Container(
        content=content_control,
        bgcolor=SURFACE_CARD,
        border=ft.Border.all(1, border_color),
        border_radius=14,
        padding=14,
    )


def metric_box(title: str, value: str, color: str, icon_name) -> ft.Container:
    return ft.Container(
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Icon(icon_name, color=color, size=18),
                        ft.Text(title, size=12, color=TEXT_MUTED),
                    ],
                    spacing=6,
                    alignment=ft.MainAxisAlignment.START,
                ),
                ft.Text(value, size=22, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
            ],
            spacing=6,
            tight=True,
        ),
        bgcolor=SURFACE_ELEVATED,
        border=ft.Border.all(1, BORDER_SUBTLE),
        border_radius=12,
        padding=12,
        expand=True,
    )


def main(page: ft.Page):
    page.title = "وحدة البصمة | BiometricApp"
    page.rtl = True
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = BG_DARK
    page.padding = 14
    page.scroll = ft.ScrollMode.AUTO

    init_db()

    page.appbar = ft.AppBar(
        bgcolor=SURFACE_CARD,
        leading=ft.Icon(ft.Icons.MEMORY, color=ACCENT_CYAN),
        title=ft.Column(
            [
                ft.Text("وحدة البصمة", size=17, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                ft.Text("Multi-Device ZK & FingerTec", size=11, color=ACCENT_CYAN),
            ],
            spacing=0,
            tight=True,
        ),
        actions=[
            ft.Container(
                content=ft.Row(
                    [
                        ft.Icon(ft.Icons.CIRCLE, size=9, color=ACCENT_GREEN),
                        ft.Text("ONLINE", size=11, weight=ft.FontWeight.BOLD, color=ACCENT_GREEN),
                    ],
                    spacing=5,
                    tight=True,
                ),
                bgcolor="#052E16",
                border=ft.Border.all(1, "#14532D"),
                border_radius=20,
                padding=ft.Padding.symmetric(horizontal=10, vertical=5),
                margin=ft.Padding.only(left=12),
            )
        ],
    )

    content_area = ft.Column(expand=True, spacing=14)

    def show_snackbar(msg: str):
        snack = ft.SnackBar(
            content=ft.Text(msg, color=TEXT_PRIMARY),
            bgcolor=SURFACE_ELEVATED,
        )
        page.overlay.append(snack)
        snack.open = True
        page.update()

    # ==================== 1. تبويب السحب والأجهزة (10 أجهزة) ====================
    dev_name_field = ft.TextField(
        label="اسم الجهاز (مثلاً: جهاز 1 - الاستعلامات)",
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    dev_ip_field = ft.TextField(
        label="عنوان IP للجهاز",
        value="192.168.1.201",
        expand=True,
        text_align=ft.TextAlign.LEFT,
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    dev_port_field = ft.TextField(
        label="Port",
        value="4370",
        width=110,
        text_align=ft.TextAlign.LEFT,
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    dev_udp_switch = ft.Switch(label="UDP", value=False, active_color=ACCENT_CYAN)

    pull_status = ft.Text("جاهز لسحب البصمات من الأجهزة...", size=13, color=TEXT_MUTED)
    pull_loader = ft.ProgressRing(visible=False, width=24, height=24, color=ACCENT_CYAN)
    devices_list_col = ft.Column(spacing=8)

    def handle_pull_single(ip_addr: str, port_val: int, udp_flag: bool, dev_label: str):
        pull_status.value = f"جاري السحب من {dev_label} ({ip_addr})..."
        pull_status.color = ACCENT_CYAN
        pull_loader.visible = True
        page.update()

        ok, msg = pull_attendance_from_device(ip_addr, port=port_val, force_udp=udp_flag)
        pull_loader.visible = False
        pull_status.value = f"{dev_label}: {msg}"
        pull_status.color = ACCENT_GREEN if ok else ACCENT_RED
        page.update()
        show_snackbar(f"{dev_label}: {msg}")

    def handle_pull_all(e):
        pull_status.value = "جاري سحب البصمات من جميع الأجهزة المضافة..."
        pull_status.color = ACCENT_CYAN
        pull_loader.visible = True
        page.update()

        ok, msg = pull_from_all_devices()
        pull_loader.visible = False
        pull_status.value = msg
        pull_status.color = ACCENT_GREEN if ok else ACCENT_RED
        page.update()
        show_snackbar("اكتملت عملية السحب الجماعي")

    def handle_delete_device(dev_id: int):
        delete_device(dev_id)
        show_snackbar("تم حذف الجهاز من القائمة")
        refresh_devices_list()

    def refresh_devices_list():
        devices_list_col.controls.clear()
        devs = get_devices()
        if not devs:
            devices_list_col.controls.append(
                tech_card(ft.Text("لم يتم إضافة أجهزة بعد. أضف أجهزتك العشرة من النموذج بالأعلى.", color=TEXT_MUTED))
            )
        else:
            for idx, (did, dname, dip, dport, dudp) in enumerate(devs, start=1):
                proto_txt = "UDP" if dudp else "TCP"
                devices_list_col.controls.append(
                    tech_card(
                        ft.Row(
                            [
                                ft.Column(
                                    [
                                        ft.Text(f"{idx}. {dname}", weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                                        ft.Text(f"IP: {dip}  •  Port: {dport}  •  {proto_txt}", size=12, color=TEXT_MUTED),
                                    ],
                                    spacing=4,
                                    expand=True,
                                ),
                                ft.Button(
                                    content=ft.Row([ft.Icon(ft.Icons.SYNC, size=16, color=BG_DARK), ft.Text("سحب", size=12, color=BG_DARK)], tight=True),
                                    bgcolor=ACCENT_CYAN,
                                    on_click=lambda ev, ip=dip, prt=dport, u=bool(dudp), nm=dname: handle_pull_single(ip, prt, u, nm),
                                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    icon_color=ACCENT_RED,
                                    on_click=lambda ev, item_id=did: handle_delete_device(item_id),
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        )
                    )
                )
        page.update()

    def handle_add_device(e):
        try:
            p_val = int(dev_port_field.value.strip() or "4370")
        except ValueError:
            p_val = 4370

        ok, msg = add_or_update_device(
            dev_name_field.value or "",
            dev_ip_field.value or "",
            port=p_val,
            force_udp=dev_udp_switch.value,
        )
        show_snackbar(msg)
        if ok:
            dev_name_field.value = ""
            refresh_devices_list()

    def build_pull_tab():
        today_str = datetime.now().strftime("%Y-%m-%d")
        _, summary = build_daily_summary(today_str)
        present_cnt = sum(1 for x in summary if "حاضر" in x["status"] or "متأخر" in x["status"])
        absent_cnt = sum(1 for x in summary if x["status"] == "غائب")
        dev_cnt = len(get_devices())

        stats_row = ft.Row(
            [
                metric_box("الأجهزة", f"{dev_cnt}/10", ACCENT_CYAN, ft.Icons.DEVICES),
                metric_box("حضور اليوم", str(present_cnt), ACCENT_GREEN, ft.Icons.VERIFIED_USER),
                metric_box("غياب", str(absent_cnt), ACCENT_RED, ft.Icons.PERSON_OFF),
            ],
            spacing=8,
        )

        add_dev_card = tech_card(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE, color=ACCENT_CYAN, size=20),
                            ft.Text("إضافة / تحديث جهاز بصمة", size=15, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                        ],
                        spacing=8,
                    ),
                    dev_name_field,
                    ft.Row([dev_ip_field, dev_port_field, dev_udp_switch], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    ft.Row(
                        [
                            ft.Button(
                                content=ft.Row([ft.Icon(ft.Icons.ADD, color=BG_DARK), ft.Text("حفظ الجهاز", weight=ft.FontWeight.BOLD, color=BG_DARK)], tight=True),
                                bgcolor=ACCENT_GREEN,
                                on_click=handle_add_device,
                                expand=True,
                                height=44,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                            ),
                            ft.Button(
                                content=ft.Row([ft.Icon(ft.Icons.CLOUD_DOWNLOAD, color=TEXT_PRIMARY), ft.Text("سحب الكل", weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY)], tight=True),
                                bgcolor=SURFACE_ELEVATED,
                                on_click=handle_pull_all,
                                expand=True,
                                height=44,
                                style=ft.ButtonStyle(
                                    shape=ft.RoundedRectangleBorder(radius=10),
                                    side=ft.BorderSide(1, ACCENT_CYAN),
                                ),
                            ),
                        ],
                        spacing=8,
                    ),
                    ft.Container(
                        content=ft.Row([pull_loader, pull_status], spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        bgcolor=SURFACE_ELEVATED,
                        border_radius=10,
                        padding=10,
                    ),
                ],
                spacing=10,
            ),
            border_color=ACCENT_CYAN,
        )

        refresh_devices_list()

        return ft.Column(
            [
                ft.Text("إدارة الأجهزة وسحب البصمات", size=20, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                stats_row,
                add_dev_card,
                ft.Text("قائمة أجهزة البصمة المحفوظة", size=15, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                devices_list_col,
            ],
            spacing=12,
        )

    # ==================== 2. تبويب السجلات والتقارير ====================
    report_search = ft.TextField(
        label="بحث بالاسم أو الرقم أو القسم",
        expand=True,
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    report_date = ft.TextField(
        label="التاريخ (YYYY-MM-DD)",
        value=datetime.now().strftime("%Y-%m-%d"),
        width=165,
        text_align=ft.TextAlign.LEFT,
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    report_mode = ft.Dropdown(
        label="نوع العرض",
        value="summary",
        options=[
            ft.dropdown.Option("summary", "ملخص الدوام والتأخير"),
            ft.dropdown.Option("raw", "سجل البصمات الخام"),
        ],
        width=175,
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    report_list = ft.Column(spacing=8)

    def refresh_reports(e=None):
        report_list.controls.clear()
        q = report_search.value or ""
        d = report_date.value or ""

        if report_mode.value == "summary":
            _, rows = build_daily_summary(d)
            filtered = [
                r for r in rows
                if not q.strip()
                or q.strip().lower() in r["name"].lower()
                or q.strip().lower() in r["emp_id"].lower()
                or q.strip().lower() in r["dept"].lower()
            ]
            if not filtered:
                report_list.controls.append(tech_card(ft.Text("لا توجد بيانات مطابقة للتاريخ أو البحث.", color=TEXT_MUTED)))
            for r in filtered:
                badge_color = ACCENT_GREEN if "حاضر" in r["status"] else (ACCENT_AMBER if "متأخر" in r["status"] or "إجازة" in r["status"] else ACCENT_RED)
                report_list.controls.append(
                    tech_card(
                        ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Text(f"{r['name']}  #{r['emp_id']}", weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                                        ft.Container(
                                            content=ft.Text(r["status"], size=11, weight=ft.FontWeight.BOLD, color=badge_color),
                                            bgcolor=SURFACE_ELEVATED,
                                            border=ft.Border.all(1, badge_color),
                                            border_radius=8,
                                            padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                                        ),
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                ),
                                ft.Text(f"القسم: {r['dept']}  •  دخول: {r['first_punch']}  •  خروج: {r['last_punch']}", size=12, color=TEXT_MUTED),
                            ],
                            spacing=6,
                        )
                    )
                )
        else:
            raw_rows = get_attendance_records(search_query=q, date_filter=d)
            if not raw_rows:
                report_list.controls.append(tech_card(ft.Text("لا توجد بصمات مسجلة لهذا الفلتر.", color=TEXT_MUTED)))
            for _, uid, name, dept, ts, st, dev_ip in raw_rows:
                report_list.controls.append(
                    tech_card(
                        ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Text(f"{name}  #{uid}", weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                                        ft.Text(f"MODE {st}", size=11, color=ACCENT_CYAN),
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                ),
                                ft.Text(f"{ts}  •  IP: {dev_ip or '-'}  •  {dept}", size=12, color=TEXT_MUTED),
                            ],
                            spacing=6,
                        )
                    )
                )
        page.update()

    def handle_export_csv(e):
        ok, msg = export_summary_to_csv(report_date.value or datetime.now().strftime("%Y-%m-%d"))
        show_snackbar(msg)

    def build_reports_tab():
        refresh_reports()
        filter_box = tech_card(
            ft.Column(
                [
                    ft.Row([report_date, report_mode], spacing=8),
                    ft.Row(
                        [
                            report_search,
                            ft.Button(
                                content=ft.Row([ft.Icon(ft.Icons.SEARCH, color=BG_DARK), ft.Text("تحديث", color=BG_DARK)], tight=True),
                                bgcolor=ACCENT_CYAN,
                                on_click=refresh_reports,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                            ),
                        ],
                        spacing=8,
                    ),
                    ft.Button(
                        content=ft.Row([ft.Icon(ft.Icons.DOWNLOAD, color=TEXT_PRIMARY), ft.Text("تصدير تقرير CSV", color=TEXT_PRIMARY)], alignment=ft.MainAxisAlignment.CENTER, tight=True),
                        bgcolor=SURFACE_ELEVATED,
                        on_click=handle_export_csv,
                        style=ft.ButtonStyle(
                            shape=ft.RoundedRectangleBorder(radius=10),
                            side=ft.BorderSide(1, ACCENT_BLUE),
                        ),
                    ),
                ],
                spacing=10,
            )
        )
        return ft.Column(
            [
                ft.Text("السجلات والتقارير", size=20, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                filter_box,
                report_list,
            ],
            spacing=12,
        )

    # ==================== 3. تبويب الموظفين ====================
    emp_id_field = ft.TextField(
        label="رقم الموظف (ID)",
        width=145,
        text_align=ft.TextAlign.LEFT,
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    emp_name_field = ft.TextField(
        label="اسم الموظف الثلاثي",
        expand=True,
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    emp_dept_field = ft.TextField(
        label="القسم / الوحدة",
        value="وحدة البصمة",
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    emp_start_field = ft.TextField(
        label="بداية الدوام",
        value="08:00",
        width=130,
        text_align=ft.TextAlign.LEFT,
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    emp_end_field = ft.TextField(
        label="نهاية الدوام",
        value="14:00",
        width=130,
        text_align=ft.TextAlign.LEFT,
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    emp_search_field = ft.TextField(
        label="بحث في الموظفين",
        expand=True,
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    emp_list_col = ft.Column(spacing=8)

    def refresh_employees(e=None):
        emp_list_col.controls.clear()
        rows = get_employees(emp_search_field.value or "")
        if not rows:
            emp_list_col.controls.append(tech_card(ft.Text("لا يوجد موظفون مضافون بعد.", color=TEXT_MUTED)))
        for eid, name, dept, s_in, s_out in rows:
            emp_list_col.controls.append(
                tech_card(
                    ft.Column(
                        [
                            ft.Text(f"{name}  •  #{eid}", weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                            ft.Text(f"القسم: {dept}  |  الدوام: {s_in} - {s_out}", size=12, color=TEXT_MUTED),
                        ],
                        spacing=4,
                    )
                )
            )
        page.update()

    def handle_save_employee(e):
        ok, msg = add_or_update_employee(
            emp_id_field.value,
            emp_name_field.value,
            emp_dept_field.value,
            emp_start_field.value,
            emp_end_field.value,
        )
        show_snackbar(msg)
        if ok:
            emp_id_field.value = ""
            emp_name_field.value = ""
            refresh_employees()

    def build_employees_tab():
        refresh_employees()
        form_card = tech_card(
            ft.Column(
                [
                    ft.Row([emp_id_field, emp_name_field], spacing=8),
                    emp_dept_field,
                    ft.Row([emp_start_field, emp_end_field], spacing=8),
                    ft.Button(
                        content=ft.Row([ft.Icon(ft.Icons.SAVE, color=BG_DARK), ft.Text("حفظ / تحديث الموظف", weight=ft.FontWeight.BOLD, color=BG_DARK)], alignment=ft.MainAxisAlignment.CENTER, tight=True),
                        bgcolor=ACCENT_CYAN,
                        on_click=handle_save_employee,
                        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                    ),
                ],
                spacing=10,
            )
        )
        search_bar = ft.Row(
            [
                emp_search_field,
                ft.Button(
                    content=ft.Row([ft.Icon(ft.Icons.SEARCH, color=TEXT_PRIMARY), ft.Text("بحث", color=TEXT_PRIMARY)], tight=True),
                    bgcolor=SURFACE_ELEVATED,
                    on_click=refresh_employees,
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10), side=ft.BorderSide(1, BORDER_SUBTLE)),
                ),
            ],
            spacing=8,
        )
        return ft.Column(
            [
                ft.Text("إدارة الموظفين والشفتات", size=20, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                form_card,
                search_bar,
                emp_list_col,
            ],
            spacing=12,
        )

    # ==================== 4. تبويب الإجازات ====================
    leave_emp_field = ft.TextField(
        label="رقم الموظف",
        width=135,
        text_align=ft.TextAlign.LEFT,
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    leave_date_field = ft.TextField(
        label="التاريخ (YYYY-MM-DD)",
        value=datetime.now().strftime("%Y-%m-%d"),
        expand=True,
        text_align=ft.TextAlign.LEFT,
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    leave_type_field = ft.Dropdown(
        label="نوع الإجازة",
        value="اعتيادية",
        options=[
            ft.dropdown.Option("اعتيادية", "اعتيادية"),
            ft.dropdown.Option("مرضية", "مرضية"),
            ft.dropdown.Option("زمنية", "زمنية"),
            ft.dropdown.Option("طارئة", "طارئة"),
        ],
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    leave_notes_field = ft.TextField(
        label="ملاحظات (اختياري)",
        bgcolor=SURFACE_ELEVATED,
        border_color=BORDER_SUBTLE,
        focused_border_color=ACCENT_CYAN,
        border_radius=10,
    )
    leave_list_col = ft.Column(spacing=8)

    def handle_delete_leave(leave_id: int):
        delete_leave(leave_id)
        show_snackbar("تم حذف الإجازة")
        refresh_leaves()

    def refresh_leaves(e=None):
        leave_list_col.controls.clear()
        rows = get_leaves()
        if not rows:
            leave_list_col.controls.append(tech_card(ft.Text("لا توجد إجازات مسجلة.", color=TEXT_MUTED)))
        for lid, eid, name, ldate, ltype, notes in rows:
            leave_list_col.controls.append(
                tech_card(
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(f"{name}  #{eid}  •  {ltype}", weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                                    ft.Text(f"التاريخ: {ldate}" + (f"  |  {notes}" if notes else ""), size=12, color=TEXT_MUTED),
                                ],
                                spacing=4,
                                expand=True,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                icon_color=ACCENT_RED,
                                on_click=lambda ev, item_id=lid: handle_delete_leave(item_id),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    )
                )
            )
        page.update()

    def handle_add_leave(e):
        ok, msg = add_leave(leave_emp_field.value, leave_date_field.value, leave_type_field.value or "اعتيادية", leave_notes_field.value or "")
        show_snackbar(msg)
        if ok:
            leave_emp_field.value = ""
            leave_notes_field.value = ""
            refresh_leaves()

    def build_leaves_tab():
        refresh_leaves()
        form_card = tech_card(
            ft.Column(
                [
                    ft.Row([leave_emp_field, leave_date_field], spacing=8),
                    leave_type_field,
                    leave_notes_field,
                    ft.Button(
                        content=ft.Row([ft.Icon(ft.Icons.ADD_TASK, color=BG_DARK), ft.Text("تسجيل الإجازة", weight=ft.FontWeight.BOLD, color=BG_DARK)], alignment=ft.MainAxisAlignment.CENTER, tight=True),
                        bgcolor=ACCENT_CYAN,
                        on_click=handle_add_leave,
                        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                    ),
                ],
                spacing=10,
            )
        )
        return ft.Column(
            [
                ft.Text("إدارة الإجازات", size=20, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                form_card,
                leave_list_col,
            ],
            spacing=12,
        )

    # ==================== التنقل بين القوائم ====================
    def render_selected_tab(index: int):
        content_area.controls.clear()
        if index == 0:
            content_area.controls.append(build_pull_tab())
        elif index == 1:
            content_area.controls.append(build_reports_tab())
        elif index == 2:
            content_area.controls.append(build_employees_tab())
        elif index == 3:
            content_area.controls.append(build_leaves_tab())
        page.update()

    page.navigation_bar = ft.NavigationBar(
        bgcolor=SURFACE_CARD,
        indicator_color=SURFACE_ELEVATED,
        selected_index=0,
        on_change=lambda e: render_selected_tab(e.control.selected_index),
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.DEVICES, label="الأجهزة"),
            ft.NavigationBarDestination(icon=ft.Icons.ASSESSMENT, label="التقارير"),
            ft.NavigationBarDestination(icon=ft.Icons.PEOPLE, label="الموظفون"),
            ft.NavigationBarDestination(icon=ft.Icons.EVENT_AVAILABLE, label="الإجازات"),
        ],
    )

    page.add(content_area)
    render_selected_tab(0)


ft.run(main)