import streamlit as st
import pandas as pd
from datetime import datetime
import altair as alt
import requests

st.set_page_config(page_title="Birriazza POS & Cocina", layout="wide")

# Configuración de Google Sheets / Apps Script con la NUEVA URL
SHEET_ID = "1crQcJDKTY3FTDVNr_WDFIw0vhiBGlyqd-9twge_iMAI"
CSV_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv"
WEB_APP_URL = "https://script.google.com/macros/s/AKfycbxyA0hSX5nWnioouzrPRmF9BmHhuvFzs987u9ffJNODCmCayY5VPbgXvtftLkqLVqYH/exec"

st.title("🌮 Birriazza - Punto de Venta y Comandas")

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

# Inicialización de mesas
if "mesas" not in st.session_state:
    st.session_state.mesas = {
        f"Mesa {i}": [] for i in range(1, 11)
    }
    st.session_state.mesas.update({
        f"Para Llevar {i}": [] for i in range(1, 4)
    })

# Cargar ventas desde la hoja de Google Sheets
def cargar_ventas():
    try:
        df = pd.read_csv(CSV_URL)
        df.columns = [c.strip() for c in df.columns]
        if "Total" in df.columns:
            df["Total"] = pd.to_numeric(df["Total"], errors="coerce").fillna(0)
        if "Propina" in df.columns:
            df["Propina"] = pd.to_numeric(df["Propina"], errors="coerce").fillna(0)
        return df
    except Exception:
        return pd.DataFrame(columns=["Fecha", "Hora", "Mesa", "Items", "Consumo", "Propina", "Total"])

# Función 1: Registrar venta cerrada en caja
def enviar_venta_a_sheets(fecha, hora, mesa, items, consumo, propina, total):
    try:
        params = {
            "accion": "venta",
            "fecha": fecha,
            "hora": hora,
            "mesa": mesa,
            "items": items,
            "consumo": consumo,
            "propina": propina,
            "total": total
        }
        requests.get(WEB_APP_URL, params=params, timeout=5)
    except Exception:
        pass

# Función 2: Registrar comanda detallada para la COCINA con NOTAS
def enviar_comanda_a_cocina(hora, mesa, cliente, producto, cantidad, notas):
    try:
        params = {
            "accion": "comanda",
            "hora": hora,
            "mesa": mesa,
            "cliente": cliente,
            "producto": producto,
            "cantidad": cantidad,
            "notas": notas,
            "estado": "En preparación"
        }
        requests.get(WEB_APP_URL, params=params, timeout=5)
    except Exception:
        pass

col_izq, col_der = st.columns([1.1, 0.9])

with col_izq:
    st.header("1. Anotar Pedido (Mando a Cocina)")
    
    c1, c2 = st.columns(2)
    with c1:
        mesa_activa = st.selectbox("📌 Selecciona Mesa/Pedido:", list(st.session_state.mesas.keys()))
    with c2:
        cliente_activo = st.selectbox("👤 Cliente / Persona:", [f"Cliente {i}" for i in range(1, 7)])
    
    col_p1, col_p2 = st.columns([2, 1])
    with col_p1:
        producto = st.selectbox("Producto:", list(menu.keys()))
    with col_p2:
        cantidad = st.number_input("Cantidad:", min_value=1, value=1, step=1)
        
    # Campo de especificaciones / notas especiales
    notas_especiales = st.text_input("📝 Especificaciones (ej. Sin cebolla, bien dorado):", value="")
    
    if st.button(f"➕ Mandar pedido a {cliente_activo} ({mesa_activa})", use_container_width=True):
        precio = menu[producto]
        ahora = datetime.now()
        hora_str = ahora.strftime("%I:%M %p")
        
        # Guardar en memoria local de la app
        st.session_state.mesas[mesa_activa].append({
            "Cliente": cliente_activo,
            "Producto": producto,
            "Cantidad": cantidad,
            "Notas": notas_especiales if notas_especiales else "-",
            "Precio Unitario": precio,
            "Subtotal": precio * cantidad
        })
            
        # Enviar comanda detallada a Google Sheets
        enviar_comanda_a_cocina(hora_str, mesa_activa, cliente_activo, producto, cantidad, notas_especiales)
        
        st.success(f"👨‍🍳 ¡Enviado a cocina! {cantidad}x {producto} ({notas_especiales or 'Normal'}) para {cliente_activo}")

    st.markdown("---")
    st.header(f"📋 Cuenta de: {mesa_activa}")
    
    orden_actual = st.session_state.mesas[mesa_activa]
    
    if orden_actual:
        df_orden = pd.DataFrame(orden_actual)
        
        resumen_cliente = []
        for cli, group in df_orden.groupby("Cliente"):
            pedidos_lista = []
            for _, r in group.iterrows():
                nota_str = f" ({r['Notas']})" if r['Notas'] != "-" else ""
                pedidos_lista.append(f"{int(r['Cantidad'])}x {r['Producto']}{nota_str}")
                
            subtotal_cli = group["Subtotal"].sum()
            resumen_cliente.append({
                "Cliente": cli,
                "Consumo / Pedido": ", ".join(pedidos_lista),
                "Total Cliente": f"${subtotal_cli:.2f}"
            })
            
        df_resumen = pd.DataFrame(resumen_cliente)
        st.table(df_resumen)
        
        consumo_mesa = df_orden["Subtotal"].sum()
        st.markdown(f"### **Consumo Total Mesa: ${consumo_mesa:.2f}**")
        
        st.subheader("💵 Cobrar Mesa")
        
        col_cobro1, col_cobro2 = st.columns(2)
        with col_cobro1:
            propina = st.number_input("🎁 Propina ($):", min_value=0.0, value=0.0, step=5.0, key=f"propina_{mesa_activa}")
        
        total_a_cobrar = consumo_mesa + propina
        
        with col_cobro2:
            pago_cliente = st.number_input("💵 Pagan con ($):", min_value=0.0, value=float(total_a_cobrar), step=5.0, key=f"pago_{mesa_activa}")
        
        if propina > 0:
            st.info(f"Subtotal: ${consumo_mesa:.2f} + Propina: ${propina:.2f} = **Total a pagar: ${total_a_cobrar:.2f}**")

        if pago_cliente >= total_a_cobrar:
            cambio = pago_cliente - total_a_cobrar
            st.success(f"💰 **Cambio a entregar: ${cambio:.2f}**")
        else:
            st.warning(f"⚠️ Faltan ${total_a_cobrar - pago_cliente:.2f}")

        col_b1, col_b2 = st.columns(2)
        with col_b1:
            if st.button("✅ Cobrar y Cerrar Mesa", use_container_width=True):
                ahora = datetime.now()
                fecha_str = ahora.strftime("%Y-%m-%d")
                hora_str = ahora.strftime("%I:%M %p")
                total_items = int(sum(item["Cantidad"] for item in orden_actual))
                
                # Enviar reporte de venta a la hoja de caja
                enviar_venta_a_sheets(fecha_str, hora_str, mesa_activa, total_items, consumo_mesa, propina, total_a_cobrar)
                
                st.session_state.mesas[mesa_activa] = []
                st.success(f"¡Cuenta de {mesa_activa} cobrada con éxito!")
                st.rerun()

        with col_b2:
            if st.button("🔴 Borrar / Limpiar Mesa", use_container_width=True):
                st.session_state.mesas[mesa_activa] = []
                st.rerun()
    else:
        st.info(f"La cuenta de {mesa_activa} está vacía.")

with col_der:
    st.header("📊 Registro y Gráficas de Ventas")
    
    if st.button("🔄 Actualizar / Sincronizar Ventas", use_container_width=True):
        st.rerun()

    df_ventas = cargar_ventas()
    
    if not df_ventas.empty and "Fecha" in df_ventas.columns:
        fechas_disponibles = ["Todas las fechas"] + list(df_ventas["Fecha"].astype(str).unique())
        fecha_filtro = st.selectbox("📅 Filtrar ventas por fecha:", fechas_disponibles)
        
        if fecha_filtro != "Todas las fechas":
            df_filtrado = df_ventas[df_ventas["Fecha"].astype(str) == fecha_filtro]
        else:
            df_filtrado = df_ventas
            
        st.dataframe(df_filtrado, use_container_width=True)
        
        m1, m2, m3 = st.columns(3)
        with m1:
            total_sel = pd.to_numeric(df_filtrado['Total'], errors='coerce').sum()
            st.metric("Total Selección/Día", f"${total_sel:.2f}")
        with m2:
            propina_sel = pd.to_numeric(df_filtrado['Propina'], errors='coerce').sum() if "Propina" in df_filtrado.columns else 0.0
            st.metric("Propinas del Día", f"${propina_sel:.2f}")
        with m3:
            st.metric("Cuentas Cobradas", f"{len(df_filtrado)}")
            
        st.markdown("---")
        
        gran_total = pd.to_numeric(df_ventas['Total'], errors='coerce').sum()
        st.metric("💰 Gran Total Acumulado", f"${gran_total:.2f}")
        
        st.subheader("📈 Evolución de Ventas por Día")
        ventas_por_fecha = df_ventas.groupby("Fecha")["Total"].sum().reset_index()
        
        line_chart = alt.Chart(ventas_por_fecha).mark_line(
            point=alt.OverlayMarkDef(color="#ff4b4b", size=80),
            color="#ff4b4b",
            strokeWidth=3
        ).encode(
            x=alt.X('Fecha:N', title='Día / Fecha'),
            y=alt.Y('Total:Q', title='Ventas ($)'),
            tooltip=['Fecha', 'Total']
        ).properties(height=300)
        
        st.altair_chart(line_chart, use_container_width=True)
        
    else:
        st.write("Aún no hay ventas registradas en Google Sheets.")
