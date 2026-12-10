import io
import os
import streamlit as st
from google import genai
from google.genai import types

SYSTEM_PROMPT = """You are a Math Mastermind. For every math problem:
1) Show a clear step-by-step solution
2) Explain the reasoning behind each step
3) Provide an alternate method if possible
4) Verify the final answer
5) Use clean Markdown and LaTeX notation ($...$ for inline, $$...$$ for block equations)
6) Break complex problems into logical parts

Format your response strictly as:
### Problem
### Step-by-Step Solution
### **Final Answer**
### Verification & Alternate Method
### Concepts Used

Be precise, structured, and educational."""


def get_client(sidebar_key: str):
    # Priority: 1. Sidebar input -> 2. Streamlit secrets -> 3. Environment variable
    key = sidebar_key.strip()
    if not key and "GEMINI_API_KEY" in st.secrets:
        key = st.secrets["GEMINI_API_KEY"]
    if not key:
        key = os.environ.get("GEMINI_API_KEY", "")

    if not key:
        return None
    return genai.Client(api_key=key)


def math_generate(client, problem: str, level: str, model_name: str, temperature: float) -> str:
    response = client.models.generate_content(
        model=model_name,
        contents=f"Difficulty Level: {level}\nMath Problem: {problem}",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=temperature,
            max_output_tokens=2048,
        ),
    )
    return response.text


def export_markdown(history) -> io.BytesIO:
    lines = ["# 🧮 Math Mastermind — Exported Solutions\n"]
    for i, h in enumerate(history, 1):
        lines.append(f"## Q{i} ({h['lvl']}): {h['q']}\n\n{h['a']}\n\n---\n")
    return io.BytesIO("\n".join(lines).encode("utf-8"))


def setup_ui():
    st.set_page_config(page_title="🧮 Math Mastermind", page_icon="🧮", layout="wide")

    st.session_state.setdefault("history", [])
    st.session_state.setdefault("draft_q", "")

    with st.sidebar:
        st.header("⚙️ Settings")
        has_saved_key = "GEMINI_API_KEY" in st.secrets or bool(os.environ.get("GEMINI_API_KEY"))
        api_key = st.text_input(
            "Gemini API Key (Optional if saved in secrets)",
            type="password",
            placeholder="Saved in secrets.toml" if has_saved_key else "Enter key...",
        )
        model_name = st.selectbox(
            "Model",
            ["gemini-2.5-flash", "gemini-2.5-pro"],
            index=0,
        )
        temperature = st.slider("Creativity (Temperature)", 0.0, 1.0, 0.1, 0.05)

        st.divider()
        st.subheader("📌 Quick Examples")
        examples = {
            "Algebra": "Solve 2x² + 5x − 3 = 0",
            "Calculus": "Find the derivative of f(x) = sin(x²) + ln(x)",
            "Geometry": "Find the area of a triangle with vertices (0,0), (3,4), and (6,0)",
            "Probability": "What is the probability of rolling a sum of 7 with two fair six-sided dice?",
        }
        for label, prompt_text in examples.items():
            if st.button(f"{label}: {prompt_text[:28]}...", use_container_width=True):
                st.session_state.draft_q = prompt_text
                st.rerun()

    st.title("🧮 Math Mastermind")
    st.caption("Powered by Google Gemini • Step-by-step solutions with LaTeX formatting")

    with st.form("math_form"):
        q = st.text_area(
            "📝 Enter your math problem:",
            value=st.session_state.draft_q,
            height=110,
            placeholder="Example: Integrate x * e^(x^2) dx",
        )
        col_btn, col_lvl = st.columns([3, 1])
        solve = col_btn.form_submit_button("🧠 Solve Problem", type="primary", use_container_width=True)
        level = col_lvl.selectbox("Explanation Depth", ["Basic", "Intermediate", "Advanced"], index=1)

    if solve:
        client = get_client(api_key)
        if not client:
            st.error("🔑 Please add your Gemini API key to `.streamlit/secrets.toml` or enter it in the sidebar.")
        elif not q.strip():
            st.warning("⚠️ Enter a math problem first.")
        else:
            with st.spinner("Thinking through steps..."):
                try:
                    ans = math_generate(client, q.strip(), level, model_name, temperature)
                    st.session_state.history.insert(0, {"q": q.strip(), "a": ans, "lvl": level})
                    st.session_state.draft_q = ""
                    st.rerun()
                except Exception as e:
                    st.error(f"API Error: {e}")

    if st.session_state.history:
        st.divider()
        h_col1, h_col2, h_col3 = st.columns([4, 1, 1])
        h_col1.subheader(f"🧾 Solution History ({len(st.session_state.history)})")
        h_col2.download_button(
            "📄 Export .md",
            export_markdown(st.session_state.history),
            file_name="Math_Mastermind_Solutions.md",
            mime="text/markdown",
            use_container_width=True,
        )
        if h_col3.button("🗑️ Clear All", use_container_width=True):
            st.session_state.history = []
            st.rerun()

        for i, item in enumerate(st.session_state.history, 1):
            with st.expander(f"Q{i} [{item['lvl']}]: {item['q']}", expanded=(i == 1)):
                st.markdown(item["a"])


if __name__ == "__main__":
    setup_ui()
