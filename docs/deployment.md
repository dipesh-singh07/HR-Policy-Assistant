# Deploy the public demo

Streamlit Community Cloud can host the guided demo without a Gemini key or a persistent disk.

1. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) and connect the public GitHub repository.
2. Select `dipesh-singh07/HR-Policy-Assistant`, branch `main`, and entry point `app.py`.
3. Choose Python 3.12 in Advanced settings and leave Secrets empty.
4. Deploy. Open the URL in a signed-out browser and verify a supported example, its source panel, **Not found**, and **Reset conversation**.
5. Add the verified URL to the README and GitHub repository website field.

The guided demo reads only the fictional sample. Live mode requires a configured index and a Gemini key. For a private live deployment, use a restricted host that injects secrets as environment variables. Build the index from an authorized PDF and keep `CHROMA_DB_DIR` on a persistent volume, or rebuild from that PDF on each new deployment. Run ingestion before starting Streamlit. Add access controls and request limits before turning on paid model usage.

[Community Cloud deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
