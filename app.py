import streamlit as st
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="Birriazza POS", layout="wide")

st.title("🌮 Birriazza - Punto de Venta")

# Menú y precios
menu = {
    "Taco": 30.0,
    "Quesabirria": 35.0,
    "Consomé extra": 12.0,
    "Birriamen": 45.0,
    "Gringa": 50.0,
    "Café": 10.0,
    "Cerveza": 15.0,
    "Refresco coca cola": 23.0,
    "Refresco manzanita": 23.0,
    "Agua simple": 15.0
}

# Inicialización de las 10 mesas y pedidos para llevar
if "mesas" not in st.session_state:
    st.session_state.mesas = {
        "Mesa 1": [],
        "Mesa 2": [],
        "Mesa 3": [],
        "Mesa 4": [],
        "Mesa 5": [],
        "Mesa 6": [],
        "Mesa 7": [],
        "Mesa 8": [],
        "Mesa 9": [],
        "Mesa 10": [],
        "Para Llevar 1": [],
        "Para Llevar 2": [],
        "Para Llevar 3": []
    }

if "ventas_del_dia" not in st.session_state:
    st.session_state.ventas_del_dia = []

col_izq, col_der = st.columns([1.2, 0.8])

with col_izq:
    st.header("1. Anotar Pedido")
    
    c1, c2 = st.columns(2)
    with c1:
        mesa_activa = st.selectbox("📌 Selecciona Mesa/Pedido:", list(st.session_state.mesas.keys()))
    with c2:
        cliente_activo = st.selectbox("👤 Cliente / Persona:", ["Cliente 1", "Cliente 2", "Cliente 3", "Cliente 4", "Cliente 5", "Cliente 6"])
    
    col_p1, col_p2 = st.columns(2)
    with col_p1:
        producto = st.selectbox("Producto:", list(menu.keys()))
    with col_p2:
        cantidad = st.number_input("Cantidad:", min_value=1, value=1, step=1)
    
    if st.button(f"➕ Agregar a {cliente_activo} ({mesa_activa})", use_container_width=True):
        precio = menu[producto]
        
        # Sumar cantidad si ya existe el mismo producto para el mismo cliente
        encontrado = False
        for item in st.session_state.mesas[mesa_activa]:
            if item["Cliente"] == cliente_activo and item["Producto"] == producto:
                item["Cantidad"] += cantidad
                item["Subtotal"] = item["Cantidad"] * precio
                encontrado = True
                break
        
        if not encontrado:
            st.session_state.mesas[mesa_activa].append({
                "Cliente": cliente_activo,
                "Producto": producto,
                "Cantidad": cantidad,
                "Precio Unitario": precio,
                "Subtotal": precio * cantidad
            })
            
        st.success(f"Agregado {cantidad}x {producto} para {cliente_activo} en {mesa_activa}")

    st.markdown("---")
    st.header(f"📋 Cuenta de: {mesa_activa}")
    
    orden_actual = st.session_state.mesas[mesa_activa]
    
    if orden_actual:
        df_orden = pd.DataFrame(orden_actual)
        
        # Agrupar todo por cliente para que CADA CLIENTE tenga solo UN renglón
        resumen_cliente = []
        for cli, group in df_orden.groupby("Cliente"):
            pedidos_str = ", ".join([f"{int(r['Cantidad'])}x {r['Producto']}" for _, r in group.iterrows()])
            subtotal_cli = group["Subtotal"].sum()
            resumen_cliente.append({
                "Cliente": cli,
                "Consumo / Pedido": pedidos_str,
                "Total Cliente": f"${subtotal_cli:.2f}"
            })
            
        df_resumen = pd.DataFrame(resumen_cliente)
        st.table(df_resumen)
        
        total_mesa = df_orden["Subtotal"].sum()
        st.markdown(f"### **Total Mesa Completa: ${total_mesa:.2f}**")
        
        st.subheader("💵 Cobrar Mesa")
        pago_cliente = st.number_input("¿Con cuánto pagan?", min_value=0.0, value=float(total_mesa), step=5.0, key=f"pago_{mesa_activa}")
        
        if pago_cliente >= total_mesa:
            cambio = pago_cliente - total_mesa
            st.success(f"💰 **Cambio a entregar: ${cambio:.2f}**")
        else:
            st.warning(f"⚠️ Faltan ${total_mesa - pago_cliente:.2f}")

        col_b1, col_b2 = st.columns(2)
        with col_b1:
            if st.button("✅ Cobrar y Cerrar Mesa", use_container_width=True):
                hora_actual = datetime.now().strftime("%I:%M %p")
                st.session_state.ventas_del_dia.append({
                    "Mesa": mesa_activa,
                    "Hora": hora_actual,
                    "Total": total_mesa,
                    "Items": sum(item["Cantidad"] for item in orden_actual)
                })
                st.session_state.mesas[mesa_activa] = []
                st.success(f"¡Cuenta de {mesa_activa} cobrada!")
                st.rerun()

        with col_b2:
            if st.button("🔴 Borrar / Limpiar Mesa", use_container_width=True):
                st.session_state.mesas[mesa_activa] = []
                st.rerun()
    else:
        st.info(f"La cuenta de {mesa_activa} está vacía.")

with col_der:
    st.header("📊 Resumen del Día")
    if st.session_state.ventas_del_dia:
        df_ventas = pd.DataFrame(st.session_state.ventas_del_dia)
        st.dataframe(df_ventas, use_container_width=True)
        
        total_acumulado = df_ventas["Total"].sum()
        total_pedidos = len(df_ventas)
        
        st.metric("Total acumulado del día", f"${total_acumulado:.2f}")
        st.metric("Mesas / Cuentas cobradas", f"{total_pedidos}")
    else:
        st.write("Aún no hay ventas cobradas hoy.")