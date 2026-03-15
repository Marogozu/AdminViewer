# AdminViewer

Aplicación para monitoreo de recursos de un PC personal, diseñada para visualizar el rendimiento de los principales componentes del sistema en tiempo real.

El programa permite observar el uso y estado de:

* CPU
* RAM
* Discos
* GPU
* Placa base (en desarrollo)

El objetivo del proyecto es proporcionar una herramienta ligera y fácil de usar para supervisar el rendimiento del sistema y detectar posibles problemas de hardware o sobrecarga.

---

# Características

* Monitoreo del uso del CPU
* Visualización del consumo de memoria RAM
* Información de actividad y uso de discos
* Monitoreo de GPU NVIDIA
* Lectura de temperatura del CPU y GPU
* Visualización de datos de hardware en tiempo real
* Soporte para placa base (en proceso)

---

# Requisitos

> [!TIP]
> Para que la aplicación funcione correctamente se necesitan los siguientes requisitos:

## 1. OpenHardwareMonitor

La aplicación utiliza **OpenHardwareMonitor (OHM)** para obtener la temperatura del CPU.

Puedes descargarlo aquí:
https://openhardwaremonitor.org/

El programa debe estar **instalado o ejecutándose** para que las lecturas de temperatura funcionen correctamente.

---

## 2. GPU NVIDIA

El monitoreo de GPU está disponible **solo para tarjetas NVIDIA**, ya que utiliza los drivers oficiales de NVIDIA instalados en el sistema.

---

# Instalación

> [!WARNING]
> Asegúrate de cumplir los requisitos antes de ejecutar la aplicación.

## 1. Clonar el repositorio

```bash
git clone https://github.com/tu-usuario/tu-repositorio.git
```

## 2. Ejecutar OpenHardwareMonitor

Instala o ejecuta OpenHardwareMonitor antes de iniciar la aplicación.

## 3. Ejecutar la aplicación

Inicia el programa desde el directorio del proyecto.

---

# Componentes monitoreados

| Componente | Información mostrada             |
| ---------- | -------------------------------- |
| CPU        | Uso del procesador y temperatura |
| RAM        | Consumo de memoria               |
| Discos     | Uso y actividad                  |
| GPU        | Uso y métricas de GPU NVIDIA     |
| Placa base | En desarrollo                    |

---

# Limitaciones

* La lectura de temperatura depende de OpenHardwareMonitor
* El monitoreo de GPU funciona solo con tarjetas NVIDIA
* Algunas funciones aún se encuentran en desarrollo

---

# Tecnologías utilizadas

* OpenHardwareMonitor
* Drivers NVIDIA
* Librerías de monitoreo del sistema
* Python
