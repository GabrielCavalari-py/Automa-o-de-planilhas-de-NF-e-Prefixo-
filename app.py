from flask import Flask, render_template, request, send_file, after_this_request
import os
import zipfile
import uuid
from datetime import datetime
from processamento import processar_planilhas

app = Flask(__name__)

# LIMITE 50MB
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.route("/")
def home():
    return render_template("index.html")


# ERRO ARQUIVO GRANDE
@app.errorhandler(413)
def arquivo_grande(e):
    return """
    <h2 style='color:red'>❌ Arquivo muito grande (máx 50MB)</h2>
    <a href="/">⬅ Voltar</a>
    """


@app.route("/upload", methods=["POST"])
def upload():

    file1 = request.files["file1"]
    file2 = request.files["file2"]

    # NOMES ÚNICOS
    nome1 = f"{uuid.uuid4().hex[:6]}_{file1.filename}"
    nome2 = f"{uuid.uuid4().hex[:6]}_{file2.filename}"

    caminho1 = os.path.join(UPLOAD_FOLDER, nome1)
    caminho2 = os.path.join(UPLOAD_FOLDER, nome2)

    file1.save(caminho1)
    file2.save(caminho2)

    resultado, retorno = processar_planilhas(
        caminho1,
        caminho2
    )

    # APAGA UPLOADS
    try:
        os.remove(caminho1)
        os.remove(caminho2)
    except:
        pass

    # ERRO VALIDAÇÃO
    if resultado is None:

        return f"""
        <h2 style='color:red'>{retorno}</h2>
        <a href="/">⬅ Voltar</a>
        """

    # NOME ZIP
    data = datetime.now().strftime("%Y%m%d")
    id_curto = uuid.uuid4().hex[:6]

    zip_nome = f"resultado_{data}_{id_curto}.zip"

    with zipfile.ZipFile(zip_nome, "w") as zipf:

        zipf.write(resultado)

        if retorno:
            zipf.write(retorno)

    # APAGA TEMP
    try:
        os.remove(resultado)

        if retorno:
            os.remove(retorno)

    except:
        pass

    return render_template(
        "resultado.html",
        arquivo=zip_nome
    )


@app.route("/download/<nome>")
def download(nome):

    @after_this_request
    def remover_arquivo(response):

        try:
            os.remove(nome)

        except Exception as e:
            print("Erro ao apagar:", e)

        return response

    return send_file(
        nome,
        as_attachment=True
    )


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5001
    )