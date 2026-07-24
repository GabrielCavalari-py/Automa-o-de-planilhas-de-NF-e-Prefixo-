import pandas as pd
import re
import uuid
from datetime import datetime




def limpar_colunas(df):

    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.normalize('NFKD')
        .str.encode('ascii', errors='ignore')
        .str.decode('utf-8')
    )

    return df



def limpar_texto(col):

    return (
        col.astype(str)
        .str.lower()
        .str.replace(r'[^a-z0-9]', '', regex=True)
        .str.strip()
    )




def extrair_nfs(texto):

    if pd.isna(texto):
        return []

    return re.findall(r'\d+', str(texto))




def validar_planilhas(df1, df2):

    colunas_df1 = [
        "emissao",
        "prefixo aeronave",
        "tipo de wo",
        "no wo / so"
    ]

    colunas_df2 = [
        "nf",
        "data"
    ]

    for col in colunas_df1:

        if col not in df1.columns:
            return f"❌ Coluna obrigatória ausente na planilha 1: {col}"

    for col in colunas_df2:

        if col not in df2.columns:
            return f"❌ Coluna obrigatória ausente na planilha 2: {col}"

    return None




def processar_planilhas(caminho1, caminho2):



    df1 = pd.read_excel(
        caminho1,
        engine="openpyxl"
    )

    df2 = pd.read_excel(
        caminho2,
        engine="openpyxl"
    )



    df1 = limpar_colunas(df1)
    df2 = limpar_colunas(df2)



    erro_validacao = validar_planilhas(df1, df2)

    if erro_validacao:
        return None, erro_validacao



    DATA1 = "emissao"
    DATA2 = "data"

    PREFIXO1 = "prefixo aeronave"

    TIPO = "tipo de wo"
    CODIGO = "no wo / so"



    colunas_nfs = [
        "danfe",
        "nfs preventiva|corretiva",
        "danfe synerjet",
        "synerjet",
        "observacao"
    ]

   

    colunas_existentes = [
        col for col in colunas_nfs
        if col in df1.columns
    ]



    df1[DATA1] = pd.to_datetime(
        df1[DATA1],
        errors="coerce"
    ).dt.date

    df2[DATA2] = pd.to_datetime(
        df2[DATA2],
        errors="coerce"
    ).dt.date



    df1[PREFIXO1] = limpar_texto(
        df1[PREFIXO1]
    )


    df2["nf_limpa"] = (
        df2["nf"]
        .astype(str)
        .str.extract(r'(\d+)')[0]
    )

    df2["nf_limpa"] = (
        df2["nf_limpa"]
        .astype(str)
        .str.lstrip("0")
    )



    df1["todas_nfs"] = (
        df1[colunas_existentes]
        .fillna("")
        .astype(str)
        .agg(" | ".join, axis=1)
    )



    df1["lista_nfs"] = (
        df1["todas_nfs"]
        .apply(extrair_nfs)
    )

    df1 = df1.explode("lista_nfs")

    df1["lista_nfs"] = (
        df1["lista_nfs"]
        .astype(str)
        .str.lstrip("0")
    )



    if "wo" not in df2.columns:
        df2["wo"] = ""

    if "so" not in df2.columns:
        df2["so"] = ""

    if "w.o.q" not in df2.columns:
        df2["w.o.q"] = ""

    if "prefixo" not in df2.columns:
        df2["prefixo"] = ""

    if "status" not in df2.columns:
        df2["status"] = ""



    df2["wo"] = df2["wo"].astype(str)
    df2["so"] = df2["so"].astype(str)
    df2["w.o.q"] = df2["w.o.q"].astype(str)
    df2["prefixo"] = df2["prefixo"].astype(str)
    df2["status"] = df2["status"].astype(str)

    erros = []

   

    for idx, row2 in df2.iterrows():

        nf = row2["nf_limpa"]
        data2 = row2[DATA2]



        if pd.isna(nf) or nf == "":

            df2.at[idx, "status"] = "NF vazia"
            continue



        candidatos = df1[
            df1["lista_nfs"] == nf
        ]


        if candidatos.empty:

            erros.append(f"{nf} (NF não encontrada)")
            df2.at[idx, "status"] = "NF não encontrada"

            continue



        candidatos = candidatos[
            candidatos[DATA1] == data2
        ]

 

        if candidatos.empty:

            erros.append(f"{nf} (data não bate)")
            df2.at[idx, "status"] = "data não bate"

            continue



        if len(candidatos) != 1:

            erros.append(f"{nf} (múltiplos candidatos)")
            df2.at[idx, "status"] = "múltiplos candidatos"

            continue



        melhor = candidatos.iloc[0]



        prefixo_encontrado = str(
            melhor[PREFIXO1]
        )

        prefixo_encontrado = (
            prefixo_encontrado
            .replace(".0", "")
            .strip()
        )

        df2.at[idx, "prefixo"] = prefixo_encontrado



        tipo = str(
            melhor[TIPO]
        ).lower()

        tipo = (
            tipo
            .replace(".", "")
            .replace("-", "")
            .replace("/", "")
            .replace(" ", "")
        )



        valor = melhor[CODIGO]

        if pd.isna(valor):

            erros.append(f"{nf} (valor vazio)")
            df2.at[idx, "status"] = "valor vazio"

            continue

        valor = str(valor).replace(".0", "").strip()



        print("---------------")
        print("NF:", nf)
        print("DATA:", data2)
        print("TIPO:", tipo)
        print("VALOR:", valor)
        print("PREFIXO:", prefixo_encontrado)



        if "woq" in tipo:

            df2.at[idx, "w.o.q"] = valor

        elif "so" in tipo:

            df2.at[idx, "so"] = valor

        elif "wo" in tipo:

            df2.at[idx, "wo"] = valor

        else:

            erros.append(f"{nf} (tipo inválido: {tipo})")
            df2.at[idx, "status"] = "tipo inválido"

            continue



        df2.at[idx, "status"] = "OK"



    data = datetime.now().strftime("%Y%m%d")

    id_curto = uuid.uuid4().hex[:6]



    nome_resultado = (
        f"resultado_{data}_{id_curto}.xlsx"
    )

    df2.to_excel(
        nome_resultado,
        index=False
    )


    nome_erros = (
        f"erros_{data}_{id_curto}.xlsx"
    )

    if erros:

        df_erros = pd.DataFrame({
            "problemas": list(set(erros))
        })

    else:

        df_erros = pd.DataFrame({
            "problemas": ["Nenhum erro encontrado"]
        })

    df_erros.to_excel(
        nome_erros,
        index=False
    )

    return nome_resultado, nome_erros