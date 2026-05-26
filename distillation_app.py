import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

# ==========================================
# 1. FRONTEND UI SETUP (Streamlit)
# ==========================================
st.set_page_config(page_title="Vacuum Distillation Train", layout="wide")

st.title("Dehydration Train: Vacuum Distillation")
st.markdown("### Project 3: Cheese Whey Valorization to Polylactic Acid (PLA)")
st.markdown("""
To drive the polycondensation of Lactic Acid into PLA, water must be aggressively removed. 
This module uses the **Ponchon-Savarit Method** on an Enthalpy-Concentration ($H-xy$) diagram to 
map the required theoretical stages, maintaining a strict operating reflux of **$2.5 R_{min}$**.
""")

with st.sidebar:
    st.header("Separation Specifications")
    st.markdown("*(Fractions of Water, the volatile component)*")
    z_F = st.slider("Feed Water Fraction, $z_F$", 0.30, 0.70, 0.50, 0.01)
    x_D = st.slider("Distillate Purity, $x_D$ (Water removed)", 0.85, 0.99, 0.95, 0.01)
    x_W = st.slider("Bottoms Purity, $x_W$ (Lactic Acid rich)", 0.01, 0.20, 0.05, 0.01)
    
    st.markdown("---")
    st.markdown("**Vacuum System Parameters:**")
    alpha = st.slider("Relative Volatility ($\\alpha_{W/LA}$)", 2.0, 6.0, 4.0, 0.1)
    
    st.markdown("""
    **Enthalpy Model (kJ/kmol):**
    - $H_L(x) = 100 + 50x$
    - $H_V(y) = 500 + 100y$
    - Operating Reflux = $2.5 \\times R_{min}$
    """)

# ==========================================
# 2. MATHEMATICAL ENGINE: Ponchon-Savarit
# ==========================================

# Enthalpy functions for Liquid and Vapor mixtures under vacuum
def H_L(x): return 100 + 50 * x
def H_V(y): return 500 + 100 * y

# Equilibrium relations
def y_eq(x): return (alpha * x) / (1 + (alpha - 1) * x)
def x_eq(y): return y / (alpha - y * (alpha - 1))

# Step 1: Calculate Feed condition (Assuming saturated liquid feed, q=1)
H_F = H_L(z_F)

# Step 2: Calculate Minimum Reflux Ratio (R_min)
# Find the tie line passing through the feed point
y_F_star = y_eq(z_F)
m_tie_F = (H_V(y_F_star) - H_L(z_F)) / (y_F_star - z_F)

# Project tie line to x_D to find Delta_D_min
H_D_min = H_L(z_F) + m_tie_F * (x_D - z_F)
R_min = (H_D_min - H_V(x_D)) / (H_V(x_D) - H_L(x_D))

# Step 3: Calculate Operating Reflux and Poles (2.5 * R_min)
R_op = 2.5 * R_min
H_Delta_D = H_V(x_D) + R_op * (H_V(x_D) - H_L(x_D))

# Overall balance line connecting Upper Pole, Feed, and Lower Pole
m_balance = (H_Delta_D - H_F) / (x_D - z_F)
H_Delta_W = H_F - m_balance * (z_F - x_W)

# Step 4: Step off the stages (Ponchon-Savarit Geometric Algorithm)
stages = []
operating_lines = []
y_current = x_D
stage_count = 0
max_stages = 40

while y_current > x_W and stage_count < max_stages:
    stage_count += 1
    
    # 1. Equilibrium Tie Line (Vapor -> Liquid)
    x_current = x_eq(y_current)
    stages.append(((x_current, H_L(x_current)), (y_current, H_V(y_current))))
    
    if x_current <= x_W:
        break # Desired purity reached!
        
    # 2. Operating Line (Liquid -> Next Vapor)
    # Switch poles if we cross the feed composition
    if x_current > z_F:
        pole_x, pole_H = x_D, H_Delta_D
    else:
        pole_x, pole_H = x_W, H_Delta_W
        
    # Line from (x_current, H_L) to Pole
    m_op = (pole_H - H_L(x_current)) / (pole_x - x_current)
    
    # Find intersection with H_V curve: H_V(y) = 500 + 100y
    y_next = (H_L(x_current) - m_op * x_current - 500) / (100 - m_op)
    
    operating_lines.append(((x_current, H_L(x_current)), (pole_x, pole_H)))
    y_current = y_next

# ==========================================
# 3. RENDER VISUALIZATION TO FRONTEND
# ==========================================
st.markdown("### Enthalpy-Concentration ($H-xy$) Diagram")
col1, col2 = st.columns([3, 1])

with col1:
    fig, ax = plt.subplots(figsize=(10, 7))
    
    # Plot Enthalpy Curves
    x_vals = np.linspace(0, 1, 100)
    ax.plot(x_vals, [H_L(x) for x in x_vals], 'b-', lw=3, label="Saturated Liquid ($H_L$)")
    ax.plot(x_vals, [H_V(x) for x in x_vals], 'r-', lw=3, label="Saturated Vapor ($H_V$)")
    ax.fill_between(x_vals, [H_L(x) for x in x_vals], [H_V(x) for x in x_vals], color='gray', alpha=0.1)

    # Plot Poles & Feed
    ax.plot(x_D, H_Delta_D, 'ko', markersize=8, label="Upper Pole ($\\Delta_D$)")
    ax.plot(x_W, H_Delta_W, 'ks', markersize=8, label="Lower Pole ($\\Delta_W$)")
    ax.plot(z_F, H_F, 'g^', markersize=10, label="Feed ($F$)")
    
    # Plot Global Balance Line (Delta_W to Delta_D through Feed)
    ax.plot([x_W, x_D], [H_Delta_W, H_Delta_D], 'g--', alpha=0.6, label="Overall Balance")
    
    # Plot Stages
    for i, tie_line in enumerate(stages):
        (xL, hL), (yV, hV) = tie_line
        # Tie line
        ax.plot([xL, yV], [hL, hV], color='purple', lw=2, zorder=3)
        ax.plot(xL, hL, 'bo', markersize=4)
        ax.plot(yV, hV, 'ro', markersize=4)
        ax.text((xL+yV)/2, (hL+hV)/2 + 15, f"{i+1}", color='purple', fontsize=9, fontweight='bold')
        
    for op_line in operating_lines:
        (xL, hL), (pX, pH) = op_line
        # Operating line (Liquid to Pole)
        ax.plot([xL, pX], [hL, pH], color='orange', lw=1, ls='--', zorder=2)

    ax.set_title("Ponchon-Savarit Method: Water-Lactic Acid Dehydration", fontsize=14)
    ax.set_xlabel("Water Mass Fraction ($x, y$)", fontsize=12)
    ax.set_ylabel("Enthalpy ($H$) [kJ/kmol]", fontsize=12)
    ax.set_xlim(0, 1)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left")
    
    st.pyplot(fig)

with col2:
    st.markdown("### Stage Summary")
    st.metric(label="Minimum Reflux ($R_{min}$)", value=f"{R_min:.2f}")
    st.metric(label="Operating Reflux ($2.5 \\times R_{min}$)", value=f"{R_op:.2f}")
    st.metric(label="Theoretical Stages Required", value=f"{stage_count}")
    
    st.markdown("---")
    st.markdown("**Design Logic:**")
    st.markdown("""
    1.  **Feed ($F$)**: Introduced as saturated liquid on the $H_L$ curve.
    2.  **Upper Pole ($\\Delta_D$)**: Positioned precisely using the $2.5 R_{min}$ constraint.
    3.  **Tie Lines (Purple)**: Equilibrium stages.
    4.  **Operating Lines (Orange dashed)**: Represent mass/energy balances passing through poles.
    """)