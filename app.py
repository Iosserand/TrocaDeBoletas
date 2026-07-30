import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import win32print
import os
import sys

# --- CONFIGURAÇÕES DE ARQUIVOS E GLOBAIS ---
ARQUIVO_ZPL = "material.prn"
ARQUIVO_CSV = "cabos_global.csv"
IMG_YAZAKI = "Yazaki_logo_mini-removebg-preview.png"
IMG_BMI = "Logo BMI.png"

dicionario_materiais = {}

# Variáveis de sessão
contador_impressoes = 0
ultima_etiqueta_zpl = None

def resource_path(relative_path):
    """ Retorna o caminho absoluto do recurso para compatibilidade com PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def carregar_csv():
    caminho_csv = resource_path(ARQUIVO_CSV)
    if not os.path.exists(caminho_csv):
        print(f"Aviso: Arquivo {ARQUIVO_CSV} não encontrado.")
        return
    try:
        with open(caminho_csv, mode='r', encoding='latin-1') as f:
            for linha in f:
                linha = linha.strip()
                if not linha or linha.startswith(';') or linha.startswith('Global'):
                    continue
                partes = linha.split(';')
                if len(partes) >= 2:
                    dicionario_materiais[partes[0].strip()] = partes[1].strip()
    except Exception as e:
        print(f"Erro CSV: {e}")

def tratar_material(codigo_cru, tipo):
    if tipo == "Terminal":
        codigo_limpo = codigo_cru.replace("-", "")
        return (" " * 13) + codigo_limpo
    else:
        return codigo_cru[3:] if len(codigo_cru) > 3 else codigo_cru

def enviar_para_impressora(zpl_data, printer_name):
    try:
        PRINTER_DEFAULTS = {"DesiredAccess": win32print.PRINTER_ACCESS_USE}
        hPrinter = win32print.OpenPrinter(printer_name, PRINTER_DEFAULTS)
        try:
            hJob = win32print.StartDocPrinter(hPrinter, 1, ("Reimpressao_YMS", None, "RAW"))
            win32print.StartPagePrinter(hPrinter)
            win32print.WritePrinter(hPrinter, zpl_data.encode('utf-8'))
            win32print.EndPagePrinter(hPrinter)
        finally:
            win32print.EndDocPrinter(hPrinter)
            win32print.ClosePrinter(hPrinter)
    except Exception as e:
        raise Exception(f"Erro ao acessar a impressora '{printer_name}': {e}")

def acionar_impressao(event=None):
    global contador_impressoes, ultima_etiqueta_zpl

    printer_name = entry_impressora.get().strip()
    lote = entry_lote.get().strip()
    material_cru = entry_material.get().strip().upper()
    tipo_selecionado = var_tipo_material.get()

    if not printer_name:
        messagebox.showwarning("Atenção", "O nome da impressora deve ser preenchido.")
        entry_impressora.focus()
        return

    if not lote or not material_cru:
        messagebox.showwarning("Atenção", "Lote e Material são obrigatórios.")
        return

    # Validações de regra de negócio
    if tipo_selecionado == "Cabo" and not material_cru.startswith("18"):
        messagebox.showwarning("Tipo Incorreto", "O código de Cabo deve iniciar com '18'.")
        return
    if tipo_selecionado == "Terminal" and not material_cru.startswith(("71", "72", "73", "70")):
        messagebox.showwarning("Tipo Incorreto", "O código de Terminal deve iniciar com '70', '71', '72' ou '73'.")
        return

    literal = material_cru if tipo_selecionado == "Terminal" else dicionario_materiais.get(material_cru, "NAO_ENCONTRADO")
    material_tratado = tratar_material(material_cru, tipo_selecionado)

    caminho_zpl = resource_path(ARQUIVO_ZPL)
    if not os.path.exists(caminho_zpl):
        messagebox.showerror("Erro", f"Arquivo base da etiqueta não encontrado.")
        return

    try:
        with open(caminho_zpl, "r", encoding="latin-1") as file:
            zpl_template = file.read()
            
        zpl_final = zpl_template.replace("[LOTE]", lote).replace("[MATERIAL]", material_cru).replace("[LITERAL]", literal).replace("[MATERIAL_TRATADO]", material_tratado)
        
        enviar_para_impressora(zpl_final, printer_name)
        
        # Sucesso: atualiza contador e salva a última etiqueta
        contador_impressoes += 1
        ultima_etiqueta_zpl = zpl_final
        lbl_contador.config(text=f"Etiquetas impressas na sessão: {contador_impressoes}")
        btn_reimprimir.config(state=tk.NORMAL) # Habilita o botão de reimpressão
        
        root.config(bg="#c1f0c1")
        root.after(200, lambda: root.config(bg="#f0f0f0"))
        
        entry_lote.delete(0, tk.END)
        entry_material.delete(0, tk.END)
        entry_lote.focus()
    except Exception as e:
        messagebox.showerror("Erro de Impressão", str(e))

def reimprimir_ultima():
    """ Envia novamente o payload da última etiqueta gerada para a impressora """
    global contador_impressoes, ultima_etiqueta_zpl
    
    if not ultima_etiqueta_zpl:
        return # Caso botão seja clicado antes de ter algo salvo (redundância de segurança)
        
    printer_name = entry_impressora.get().strip()
    if not printer_name:
        messagebox.showwarning("Atenção", "O nome da impressora deve ser preenchido.")
        entry_impressora.focus()
        return

    try:
        enviar_para_impressora(ultima_etiqueta_zpl, printer_name)
        
        # Incrementa contador também na reimpressão
        contador_impressoes += 1
        lbl_contador.config(text=f"Etiquetas impressas na sessão: {contador_impressoes}")
        
        # Feedback visual amarelo/laranja claro para diferenciar da impressão normal
        root.config(bg="#fff3cd")
        root.after(200, lambda: root.config(bg="#f0f0f0"))
    except Exception as e:
        messagebox.showerror("Erro de Reimpressão", str(e))

# --- INTERFACE GRÁFICA ---
root = tk.Tk()
root.title("YMS - Reimpressão de Etiquetas")
root.geometry("500x560")
root.config(bg="#f0f0f0")
root.eval('tk::PlaceWindow . center')

carregar_csv()

# CABEÇALHO
header_frame = tk.Frame(root, bg="#f0f0f0")
header_frame.pack(fill=tk.X, padx=10, pady=5)

caminho_yazaki = resource_path(IMG_YAZAKI)
if os.path.exists(caminho_yazaki):
    img_y = Image.open(caminho_yazaki)
    img_y = img_y.resize((120, 40), Image.LANCZOS)
    logo_yazaki = ImageTk.PhotoImage(img_y)
    tk.Label(header_frame, image=logo_yazaki, bg="#f0f0f0").pack(side=tk.LEFT)

# CONTEÚDO PRINCIPAL
main_frame = tk.Frame(root, bg="#f0f0f0", padx=30)
main_frame.pack(expand=True, fill=tk.BOTH)

tk.Label(main_frame, text="Nome de Compartilhamento:", font=("Segoe UI", 11, "bold"), bg="#f0f0f0").pack(anchor="w", pady=(10, 0))
entry_impressora = tk.Entry(main_frame, font=("Consolas", 12), width=40)
entry_impressora.insert(0, "Adicione aqui o nome de compartilhamento da impressora") # Placeholder inicial
entry_impressora.pack(pady=(0, 15))

var_tipo_material = tk.StringVar(value="Cabo")
frame_opcoes = tk.Frame(main_frame, bg="#f0f0f0")
frame_opcoes.pack(anchor="w", pady=(5, 15))

tk.Label(frame_opcoes, text="Tipo do Material:", font=("Segoe UI", 11, "bold"), bg="#f0f0f0").pack(side=tk.LEFT, padx=(0, 10))
tk.Radiobutton(frame_opcoes, text="Cabo", variable=var_tipo_material, value="Cabo", font=("Segoe UI", 11), bg="#f0f0f0").pack(side=tk.LEFT, padx=5)
tk.Radiobutton(frame_opcoes, text="Terminal", variable=var_tipo_material, value="Terminal", font=("Segoe UI", 11), bg="#f0f0f0").pack(side=tk.LEFT)

tk.Label(main_frame, text="Código do Lote:", font=("Segoe UI", 11, "bold"), bg="#f0f0f0").pack(anchor="w")
entry_lote = tk.Entry(main_frame, font=("Consolas", 14), width=40)
entry_lote.pack(pady=(0, 15))
entry_lote.bind('<Return>', lambda e: entry_material.focus())

tk.Label(main_frame, text="Código do Material:", font=("Segoe UI", 11, "bold"), bg="#f0f0f0").pack(anchor="w")
entry_material = tk.Entry(main_frame, font=("Consolas", 14), width=40)
entry_material.pack(pady=(0, 20))
entry_material.bind('<Return>', acionar_impressao)

# Frame para agrupar os botões lado a lado
frame_botoes = tk.Frame(main_frame, bg="#f0f0f0")
frame_botoes.pack(fill=tk.X, pady=(0, 10))

btn_print = tk.Button(frame_botoes, text="IMPRIMIR (ENTER)", font=("Segoe UI", 11, "bold"), bg="#28a745", fg="white", command=acionar_impressao, cursor="hand2")
btn_print.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 5), ipady=8)

# Botão de reimpressão começa desativado (state=tk.DISABLED)
btn_reimprimir = tk.Button(frame_botoes, text="REIMPRIMIR", font=("Segoe UI", 11, "bold"), bg="#ffc107", fg="black", command=reimprimir_ultima, cursor="hand2", state=tk.DISABLED)
btn_reimprimir.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(5, 0), ipady=8)

# Label do Contador
lbl_contador = tk.Label(main_frame, text="Etiquetas impressas na sessão: 0", font=("Segoe UI", 10, "italic"), bg="#f0f0f0", fg="#555555")
lbl_contador.pack(anchor="e") # Alinha à direita

# RODAPÉ
footer_frame = tk.Frame(root, bg="white", height=60)
footer_frame.pack(fill=tk.X, side=tk.BOTTOM)
footer_frame.pack_propagate(False)

caminho_bmi = resource_path(IMG_BMI)
if os.path.exists(caminho_bmi):
    img_b = Image.open(caminho_bmi)
    img_b = img_b.resize((90, 35), Image.LANCZOS)
    logo_bmi = ImageTk.PhotoImage(img_b)
    tk.Label(footer_frame, image=logo_bmi, bg="white").pack(side=tk.LEFT, padx=10)

tk.Label(footer_frame, text="Desenvolvido por: ", font=("Segoe UI", 9), bg="white").pack(side=tk.LEFT, padx=(50, 0))
tk.Label(footer_frame, text="Iosserand Sant'Ana", font=("Segoe UI", 9, "bold"), bg="white").pack(side=tk.LEFT)

entry_lote.focus()
root.mainloop()