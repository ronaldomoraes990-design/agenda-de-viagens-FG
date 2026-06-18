# FG Agenda Executiva Online

Aplicativo online em Streamlit para gerar a Agenda Executiva de Viagem da FG Viagens Corporate.

## Como rodar localmente

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Como publicar online no Streamlit Cloud

1. Crie uma conta em https://streamlit.io/cloud
2. Crie um repositório no GitHub chamado `fg-agenda-online`.
3. Envie estes arquivos para o repositório.
4. No Streamlit Cloud, clique em **New app**.
5. Escolha o repositório.
6. Em **Main file path**, coloque:

```text
streamlit_app.py
```

7. Clique em **Deploy**.

O Streamlit vai gerar um link online para você compartilhar.

## Arquivos necessários

- `streamlit_app.py`
- `requirements.txt`
- `assets/template_exato.png`
