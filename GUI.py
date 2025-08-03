import paramiko
import tkinter as tk
from tkinter import messagebox, scrolledtext, Toplevel
import threading
import time

# Información de los dispositivos y su posición en la topología
devices = {
    "R1": {"ip": "5.5.5.14", "coords": (500, 150), "type": "router"},
    "R2": {"ip": "5.5.5.2", "coords": (300, 50), "type": "router"},
    "R3": {"ip": "5.5.5.6", "coords": (300, 250), "type": "router"},
    "R4": {"ip": "5.5.5.1", "coords": (100, 150), "type": "router"},
    "ISP": {"ip": "5.5.5.22", "coords": (700, 150), "type": "router"},
    "PC1": {"ip": "192.168.1.10", "coords": (50, 50), "type": "pc"},
    "PC2": {"ip": "192.168.1.11", "coords": (150, 50), "type": "pc"},
    "PC3": {"ip": "192.168.2.10", "coords": (50, 350), "type": "pc"},
    "Ubuntu20-1": {"ip": "192.168.2.11", "coords": (150, 350), "type": "pc"},
    "Switch1": {"coords": (100, 100), "type": "switch"},
    "Switch2": {"coords": (100, 300), "type": "switch"}
}

# Información de los enlaces entre dispositivos
links = [
    ("PC1", "Switch1"), ("PC2", "Switch1"), ("Switch1", "R4"),
    ("PC3", "Switch2"), ("Ubuntu20-1", "Switch2"), ("Switch2", "R4"),
    ("R4", "R2"), ("R4", "R3"),
    ("R2", "R1"), ("R3", "R1"), ("R1", "ISP")
]

# Estado de los enlaces (True = activo, False = pausado)
link_status = {link: True for link in links}

# Función para validar la IP ingresada
def is_valid_ip(ip):
    return any(device.get("ip") == ip for device in devices.values())

# Función para conectar por SSH con validación
def connect_ssh():
    ip = ip_entry.get()
    username = username_entry.get()
    password = password_entry.get()

    if not is_valid_ip(ip):
        messagebox.showerror("Error de Conexión", "Dirección IP no válida.")
        return

    try:
        # Crear el cliente SSH
        ssh_client = paramiko.SSHClient()
        ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh_client.connect(hostname=ip, username=username, password=password)

        # Mostrar mensaje de conexión exitosa
        output_text.insert(tk.END, f"Conectado a {ip}\n")
        
        # Habilitar los botones de consulta en una nueva ventana
        open_query_window(ssh_client, ip)

    except paramiko.AuthenticationException:
        messagebox.showerror("Error de Conexión", "Usuario o contraseña incorrectos.")
    except Exception as e:
        messagebox.showerror("Error de Conexión", str(e))

# Función para abrir la ventana de consulta
def open_query_window(ssh_client, ip):
    query_window = Toplevel(root)
    query_window.title("Consultas de Red")
    
    # Crear el frame principal en la nueva ventana
    main_frame = tk.Frame(query_window)
    main_frame.pack(fill=tk.BOTH, expand=True)
    
    # Crear el frame izquierdo para los botones de consulta
    left_frame = tk.Frame(main_frame)
    left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

    # Crear el frame derecho para el área de texto de salida
    right_frame = tk.Frame(main_frame)
    right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    # Crear botones para las consultas
    query_types = {
        "Listas de control de acceso (ACL)": "show access-lists",
        "Protocolo de configuración dinámica de host (DHCP)": "show ip dhcp binding",
        "Traducción de direcciones de red (NAT)": "show ip nat translations",
        "LAN virtuales (VLAN)": "show vlan brief",
        "Protocolo simple de administración de red (SNMP)": "show snmp",
        "Equilibrio de carga y alta disponibilidad": "show glbp",
        "Calidad de servicio (QoS)": "show policy-map",
        "Protocolos de enrutamiento": "show ip protocols"
    }

    def create_button(command):
        def button_command():
            output_text_query.delete("1.0", tk.END)
            try:
                stdin, stdout, stderr = ssh_client.exec_command(command)
                stdout.channel.recv_exit_status()  # Esperar a que el comando termine
                output = stdout.read().decode() + stderr.read().decode()
                output_text_query.insert(tk.END, f"Resultado de la consulta '{command}':\n{output}\n")
            except Exception as e:
                output_text_query.delete("1.0", tk.END)
                output_text_query.insert(tk.END, f"Error ejecutando el comando: {str(e)}\n")

        return button_command

    for query, command in query_types.items():
        button = tk.Button(left_frame, text=query, command=create_button(command))
        button.pack(fill=tk.X, pady=5)
    
    # Botón para cerrar la conexión
    close_button = tk.Button(left_frame, text="Cerrar Conexión", command=lambda: close_connection(ssh_client, query_window))
    close_button.pack(fill=tk.X, pady=5)

    # Crear un área de texto desplazable para mostrar la salida de las consultas
    global output_text_query
    output_text_query = scrolledtext.ScrolledText(right_frame, width=50, height=20)
    output_text_query.pack(fill=tk.BOTH, expand=True, pady=10)

    # Mostrar mensaje de conexión en la nueva ventana
    output_text_query.insert(tk.END, f"Conectado a {ip}\n")

# Función para cerrar la conexión
def close_connection(ssh_client, query_window):
    ssh_client.close()
    query_window.destroy()

# Función para actualizar el estado de la topología
def update_topology_status():
    canvas.delete("all")
    draw_topology()
    root.after(1000, update_topology_status)  # Actualiza cada 1 segundo

# Función para verificar el estado del enlace
def check_link_status(dev1, dev2):
    return link_status.get((dev1, dev2), True) and link_status.get((dev2, dev1), True)

# Función para simular el monitoreo de enlaces (dummy function)
def monitor_links():
    while True:
        time.sleep(2)  # Actualizar cada 2 segundos

# Función para dibujar la topología
def draw_topology():
    for link in links:
        dev1, dev2 = link
        if dev1 in devices and dev2 in devices:
            x1, y1 = devices[dev1]["coords"]
            x2, y2 = devices[dev2]["coords"]
            color = "green" if check_link_status(dev1, dev2) else "red"
            canvas.create_line(x1, y1, x2, y2, fill=color, width=2)

    for dev, data in devices.items():
        x, y = data["coords"]
        if data["type"] == "router":
            canvas.create_oval(x-20, y-20, x+20, y+20, fill="lightblue")
            canvas.create_text(x, y, text=dev, font=("Arial", 12, "bold"))
        elif data["type"] == "pc":
            canvas.create_rectangle(x-15, y-15, x+15, y+15, fill="lightgrey")
            canvas.create_text(x, y, text=dev, font=("Arial", 10, "bold"))
        elif data["type"] == "switch":
            canvas.create_rectangle(x-20, y-10, x+20, y+10, fill="orange")
            canvas.create_text(x, y, text=dev, font=("Arial", 10, "bold"))
        
        if "ip" in data:
            canvas.create_text(x, y+30, text=data["ip"], font=("Arial", 8))

    # Añadir etiquetas de subredes
    canvas.create_text((devices["R2"]["coords"][0] + devices["R1"]["coords"][0]) // 2,
                       (devices["R2"]["coords"][1] + devices["R1"]["coords"][1]) // 2,
                       text="5.5.5.12 /30", font=("Arial", 8), fill="black")

    canvas.create_text((devices["R3"]["coords"][0] + devices["R1"]["coords"][0]) // 2,
                       (devices["R3"]["coords"][1] + devices["R1"]["coords"][1]) // 2,
                       text="5.5.5.16 /30", font=("Arial", 8), fill="black")

    canvas.create_text((devices["R2"]["coords"][0] + devices["R4"]["coords"][0]) // 2,
                       (devices["R2"]["coords"][1] + devices["R4"]["coords"][1]) // 2,
                       text="5.5.5.0 /30", font=("Arial", 8), fill="black")

    canvas.create_text((devices["R3"]["coords"][0] + devices["R4"]["coords"][0]) // 2,
                       (devices["R3"]["coords"][1] + devices["R4"]["coords"][1]) // 2,
                       text="5.5.5.4 /30", font=("Arial", 8), fill="black")

    canvas.create_text((devices["R1"]["coords"][0] + devices["ISP"]["coords"][0]) // 2,
                       (devices["R1"]["coords"][1] + devices["ISP"]["coords"][1]) // 2,
                       text="5.5.5.20 /30", font=("Arial", 8), fill="black")

# Crear la ventana principal
root = tk.Tk()
root.title("Conexión SSH y Topología de Red")

# Crear el frame superior para la configuración SSH
top_frame = tk.Frame(root)
top_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=10)

login_frame = tk.Frame(top_frame)
login_frame.pack(expand=True)

# Elementos de la configuración SSH
tk.Label(login_frame, text="Dirección IP:").grid(row=0, column=0, padx=10, pady=10, sticky='e')
ip_entry = tk.Entry(login_frame)
ip_entry.grid(row=0, column=1, padx=10, pady=10)

tk.Label(login_frame, text="Nombre de Usuario:").grid(row=1, column=0, padx=10, pady=10, sticky='e')
username_entry = tk.Entry(login_frame)
username_entry.grid(row=1, column=1, padx=10, pady=10)
username_entry.insert(0, "admin")  # Establecer "admin" como usuario por defecto

tk.Label(login_frame, text="Contraseña:").grid(row=2, column=0, padx=10, pady=10, sticky='e')
password_entry = tk.Entry(login_frame, show="*")
password_entry.grid(row=2, column=1, padx=10, pady=10)
password_entry.insert(0, "admin1")  # Establecer "admin1" como contraseña por defecto

connect_button = tk.Button(login_frame, text="Conectar", command=connect_ssh)
connect_button.grid(row=3, column=0, columnspan=2, pady=10)

# Crear el frame inferior para la topología de red
bottom_frame = tk.Frame(root)
bottom_frame.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True, padx=10, pady=10)

# Elementos de la topología de red
canvas = tk.Canvas(bottom_frame, width=800, height=500, bg="white")
canvas.pack(fill=tk.BOTH, expand=True)

# Crear un área de texto desplazable para mostrar mensajes de conexión
output_text = scrolledtext.ScrolledText(bottom_frame, width=50, height=10)
output_text.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True, pady=10)

# Dibujar la topología inicial
draw_topology()

# Iniciar el monitoreo de enlaces en un hilo separado
threading.Thread(target=monitor_links, daemon=True).start()

# Iniciar la actualización de la topología
update_topology_status()

# Iniciar el bucle principal de la interfaz
root.mainloop()
