import time
import psutil
import tkinter as tk
from tkinter import ttk
import subprocess


def gb(x_bytes: float) -> float:
    return x_bytes / (1024**3)


#  GPU NVIDIA via NVML
def get_nvidia_gpu_info():
    """
    Devuelve (gpus, err). Si falla, gpus=[] y err=str.
    """
    try:
        import pynvml  # provisto por nvidia-ml-py
        pynvml.nvmlInit()

        gpus = []
        count = pynvml.nvmlDeviceGetCount()
        for i in range(count):
            h = pynvml.nvmlDeviceGetHandleByIndex(i)

            raw_name = pynvml.nvmlDeviceGetName(h)
            if isinstance(raw_name, bytes):
                name = raw_name.decode("utf-8", errors="ignore")
            else:
                name = str(raw_name)

            util = pynvml.nvmlDeviceGetUtilizationRates(h)
            mem = pynvml.nvmlDeviceGetMemoryInfo(h)
            temp = pynvml.nvmlDeviceGetTemperature(h, pynvml.NVML_TEMPERATURE_GPU)

            power_w = None
            try:
                power_w = pynvml.nvmlDeviceGetPowerUsage(h) / 1000.0
            except Exception:
                pass

            gpus.append({
                "index": i,
                "name": name,
                "gpu_util": int(util.gpu),
                "vram_used_gb": mem.used / (1024**3),
                "vram_total_gb": mem.total / (1024**3),
                "temp_c": int(temp),
                "power_w": power_w
            })

        try:
            pynvml.nvmlShutdown()
        except Exception:
            pass

        return gpus, None
    except Exception as e:
        return [], str(e)


def get_gpu_names_wmic():
    """Fallback: nombre de GPU."""
    try:
        out = subprocess.check_output(
            ["wmic", "path", "win32_VideoController", "get", "Name"],
            text=True,
            stderr=subprocess.DEVNULL
        )
        lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
        names = [ln for ln in lines if ln.lower() != "name"]
        return names
    except Exception:
        return []


# Temps via WMI
def get_wmi_temperature_map():
    """
    Lee temps desde root\\OpenHardwareMonitor.
    Devuelve (dict name->tempC, err)
    """
    try:
        import wmi  # type: ignore
    except Exception as e:
        return {}, f"Falta wmi/pywin32: {e}"

    try:
        c = wmi.WMI(namespace="root\\OpenHardwareMonitor")
        temps = {}
        for s in c.Sensor():
            if getattr(s, "SensorType", None) == "Temperature":
                name = getattr(s, "Name", "N/A")
                val = getattr(s, "Value", None)
                if val is not None:
                    temps[str(name)] = float(val)
        if not temps:
            return {}, "No hay sensores en root\\OpenHardwareMonitor. ¿OpenHardwareMonitor está abierto?"
        return temps, None
    except Exception as e:
        return {}, f"Error leyendo WMI OpenHardwareMonitor: {e}"


def pick_temp(temps: dict, keywords: tuple[str, ...]):
    """Devuelve la primera temp cuyo nombre contenga cualquiera de los keywords."""
    for k in keywords:
        for name, val in temps.items():
            if k.lower() in name.lower():
                return name, val
    return None, None


class MonitorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Monitor de Rendimiento")
        self.geometry("980x560")
        self.minsize(980, 560)

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        self.refresh_ms = 1000

        try:
            psutil.cpu_percent(interval=None)
        except Exception:
            pass

        self._build_ui()
        self.after(100, self._update_loop)

    def _build_ui(self):
        container = ttk.Frame(self, padding=12)
        container.pack(fill="both", expand=True)

        # Header: titulo a la izquierda + botón arriba a la derecha
        header = ttk.Frame(container)
        header.pack(fill="x", pady=(0, 10))

        ttk.Label(header, text="Monitor de Rendimiento", font=("Segoe UI", 16, "bold")).pack(side="left")
        ttk.Button(header, text="Actualizar ahora", command=self._update_once).pack(side="right")

        top = ttk.Frame(container)
        top.pack(fill="x")

        top.columnconfigure(0, weight=1, uniform="col")
        top.columnconfigure(1, weight=1, uniform="col")
        top.columnconfigure(2, weight=1, uniform="col")

        self.cpu_card = self._make_card(top, "CPU")
        self.ram_card = self._make_card(top, "RAM")
        self.gpu_card = self._make_card(top, "GPU")

        self.cpu_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=(0, 8))
        self.ram_card.grid(row=0, column=1, sticky="nsew", padx=(0, 8), pady=(0, 8))
        self.gpu_card.grid(row=0, column=2, sticky="nsew", pady=(0, 8))

        self.other_card = self._make_card(top, "Placa ")
        self.other_card.grid(row=1, column=0, columnspan=3, sticky="nsew")
        self._set_card_text(self.other_card, "—")

        ttk.Label(container, text="Discos", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(14, 6))

        disks_frame = ttk.Frame(container)
        disks_frame.pack(fill="x")

        cols = ("device", "mount", "usage", "used", "total")
        # Ajusta height para que sea compacto (ej: 4-6)
        self.disks_tree = ttk.Treeview(disks_frame, columns=cols, show="headings", height=5)

        for k, t in [("device", "Disco"), ("mount", "Montaje"), ("usage", "Uso %"),
                     ("used", "Usado (GB)"), ("total", "Total (GB)")]:
            self.disks_tree.heading(k, text=t)

        self.disks_tree.column("device", width=180)
        self.disks_tree.column("mount", width=160)
        self.disks_tree.column("usage", width=70, anchor="center")
        self.disks_tree.column("used", width=120, anchor="e")
        self.disks_tree.column("total", width=120, anchor="e")

        vsb = ttk.Scrollbar(disks_frame, orient="vertical", command=self.disks_tree.yview)
        self.disks_tree.configure(yscrollcommand=vsb.set)

        # IMPORTANTE: fill="x" para que no crezca alto; solo ancho
        self.disks_tree.pack(side="left", fill="x", expand=True)
        vsb.pack(side="right", fill="y")

        bottom = ttk.Frame(container)
        bottom.pack(fill="x", pady=(12, 0))

        self.status = ttk.Label(bottom, text="Iniciando...", foreground="#555")
        self.status.pack(side="left")

    def _make_card(self, parent, title):
        frame = ttk.Frame(parent, padding=10, relief="ridge")
        ttk.Label(frame, text=title, font=("Segoe UI", 11, "bold")).pack(anchor="w")
        text = tk.Text(frame, height=6, wrap="word", borderwidth=0)
        text.pack(fill="both", expand=True, pady=(6, 0))
        text.configure(state="disabled")
        frame.text = text
        return frame

    def _set_card_text(self, card, content: str):
        card.text.configure(state="normal")
        card.text.delete("1.0", "end")
        card.text.insert("1.0", content)
        card.text.configure(state="disabled")

    def _update_disks(self):
        for item in self.disks_tree.get_children():
            self.disks_tree.delete(item)

        for p in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(p.mountpoint)
                self.disks_tree.insert(
                    "", "end",
                    values=(p.device, p.mountpoint, f"{usage.percent:.1f}",
                            f"{gb(usage.used):.2f}", f"{gb(usage.total):.2f}")
                )
            except Exception:
                continue

    def _update_once(self):
        # Temps WMI
        wmi_temps, wmi_err = get_wmi_temperature_map()

        # CPU
        cpu_percent = psutil.cpu_percent(interval=None)
        freq = psutil.cpu_freq()
        freq_mhz = f"{freq.current:.0f} MHz" if freq else "N/A"

        cpu_pkg_name, cpu_pkg_val = pick_temp(wmi_temps, ("CPU Package", "Tctl", "Package"))
        cpu_ccd_name, cpu_ccd_val = pick_temp(wmi_temps, ("CPU CCD", "CCD"))

        cpu_lines = [f"Uso: {cpu_percent:.1f}%", f"Frecuencia: {freq_mhz}"]
        if cpu_pkg_val is not None:
            cpu_lines.append(f"Temp (Package): {cpu_pkg_val:.1f}°C")
        if cpu_ccd_val is not None and cpu_ccd_name != cpu_pkg_name:
            cpu_lines.append(f"Temp (CCD): {cpu_ccd_val:.1f}°C")
        if (cpu_pkg_val is None and cpu_ccd_val is None) and wmi_err:
            cpu_lines.append(f"(Temps no disponibles: {wmi_err})")

        self._set_card_text(self.cpu_card, "\n".join(cpu_lines))

        # RAM
        vm = psutil.virtual_memory()
        self._set_card_text(
            self.ram_card,
            f"Uso: {vm.percent:.1f}%\nUsada: {gb(vm.used):.2f} GB\nTotal: {gb(vm.total):.2f} GB"
        )

        # GPU
        gpus, nvml_err = get_nvidia_gpu_info()
        if gpus:
            g = gpus[0]
            power_txt = f"{g['power_w']:.1f} W" if g["power_w"] is not None else "N/A"
            gpu_txt = (
                f"{g['name']}\n"
                f"Temp: {g['temp_c']}°C | Uso: {g['gpu_util']}% | Power: {power_txt}\n"
                f"VRAM: {g['vram_used_gb']:.2f}/{g['vram_total_gb']:.2f} GB"
            )
        else:
            gpu_core_name, gpu_core_val = pick_temp(wmi_temps, ("GPU Core", "GPU"))
            names = get_gpu_names_wmic()
            name_line = names[0] if names else "GPU (no detectada)"

            lines = [name_line]
            if gpu_core_val is not None:
                lines.append(f"Temp (GPU Core): {gpu_core_val:.1f}°C")
            if nvml_err:
                lines.append(f"(NVML no disponible: {nvml_err})")
            gpu_txt = "\n".join(lines)

        self._set_card_text(self.gpu_card, gpu_txt)

        # Otros
        used_keys = set()
        if cpu_pkg_name:
            used_keys.add(cpu_pkg_name)
        if cpu_ccd_name:
            used_keys.add(cpu_ccd_name)
        gpu_core_name, _ = pick_temp(wmi_temps, ("GPU Core",))
        if gpu_core_name:
            used_keys.add(gpu_core_name)

        other_items = []
        for name, val in wmi_temps.items():
            if name in used_keys:
                continue
            other_items.append((name, val))

        have_useful = (cpu_pkg_val is not None) or (gpu_core_name is not None)
        if have_useful:
            other_items = [(n, v) for (n, v) in other_items if "temperature #" not in n.lower()]

        other_items.sort(key=lambda x: x[0].lower())

        self._set_card_text(
            self.other_card,
            "—" if not other_items else "\n".join([f"{n}: {v:.1f}°C" for (n, v) in other_items[:10]])
        )

        # Discos + status
        self._update_disks()
        self.status.config(text=f"Última actualización: {time.strftime('%H:%M:%S')}")

    def _update_loop(self):
        try:
            self._update_once()
        except Exception as e:
            self.status.config(text=f"Error actualizando: {e}")
        self.after(self.refresh_ms, self._update_loop)


if __name__ == "__main__":
    app = MonitorApp()
    app.mainloop()