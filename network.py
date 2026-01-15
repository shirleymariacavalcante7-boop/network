import customtkinter as ctk
import json
import os
import hashlib
import requests
from datetime import datetime
from tkinter import filedialog, messagebox
from PIL import Image

# --- CONFIGURAÇÕES FIREBASE ---
FIREBASE_URL = "https://pt2cc-7d68f-default-rtdb.firebaseio.com/"

# --- DESIGN ---
TEMAS = {
    "Azul": {"primaria": "#3b5998", "hover": "#2d4373"},
    "Rosa": {"primaria": "#FF4B91", "hover": "#D43073"},
    "Verde": {"primaria": "#28A745", "hover": "#1E7E34"},
    "Roxo": {"primaria": "#8A2BE2", "hover": "#6A1B9A"}
}
COR_FUNDO = "#1A1A1B"
COR_CARD = "#272729"
COR_OUTRO_BALAO = "#3E4042"

class Network:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("network")
        self.root.geometry("500x850")
        self.root.configure(fg_color=COR_FUNDO)
        
        self.usuario_logado = None
        self.dados = self.carregar_dados()
        self.tema_ativo = TEMAS["Azul"]
        
        # Variáveis de Controle de Interface
        self.aba_atual = "login"
        self.amigo_chat_atual = None
        
        self.tela_login()
        self.iniciar_auto_refresh()

    # --- LÓGICA DE SINCRONIZAÇÃO (FIREBASE) ---
    def carregar_dados(self):
        try:
            response = requests.get(f"{FIREBASE_URL}.json", timeout=5)
            data = response.json()
            if not data: return {"usuarios": {}, "conversas": {}, "feed": []}
            data.setdefault("feed", [])
            data.setdefault("usuarios", {})
            data.setdefault("conversas", {})
            return data
        except:
            return self.dados if hasattr(self, 'dados') else {"usuarios": {}, "conversas": {}, "feed": []}

    def salvar_dados(self):
        try:
            requests.put(f"{FIREBASE_URL}.json", json=self.dados, timeout=5)
        except:
            print("Erro de conexão com o servidor.")

    # --- LÓGICA DE AUTO-REFRESH ---
    def iniciar_auto_refresh(self):
        if self.usuario_logado:
            novos_dados = self.carregar_dados()
            if novos_dados != self.dados:
                self.dados = novos_dados
                self.usuario_logado = self.dados["usuarios"].get(self.usuario_logado["nome"])
                self.atualizar_interface_ativa()
        self.root.after(5000, self.iniciar_auto_refresh)

    def atualizar_interface_ativa(self):
        if self.aba_atual == "mural":
            self.mostrar_feed(auto=True)
        elif self.aba_atual == "amigos":
            self.mostrar_lista_amigos(auto=True)
        elif self.aba_atual == "chat" and self.amigo_chat_atual:
            self.carregar_baloes(self.amigo_chat_atual)

    # --- UTILITÁRIOS ---
    def limpar_janela(self):
        for widget in self.root.winfo_children(): widget.destroy()

    def obter_foto(self, nome_usuario, tamanho=(40, 40)):
        user_data = self.dados["usuarios"].get(nome_usuario, {})
        caminho = user_data.get("foto")
        if caminho and os.path.exists(caminho):
            try:
                img_pil = Image.open(caminho)
                return ctk.CTkImage(img_pil, size=tamanho)
            except: pass
        img_pil = Image.new('RGB', tamanho, color=self.tema_ativo["primaria"])
        return ctk.CTkImage(img_pil, size=tamanho)

    # --- TELAS DE ACESSO ---
    def tela_login(self):
        self.limpar_janela()
        self.aba_atual = "login"
        ctk.CTkLabel(self.root, text="network", font=("Tahoma", 60, "bold"), text_color="#3b5998").pack(pady=(100, 20))
        frame = ctk.CTkFrame(self.root, fg_color=COR_CARD, corner_radius=0)
        frame.pack(pady=20, padx=40, fill="both")
        self.ent_nome = ctk.CTkEntry(frame, placeholder_text="Usuário", width=280, height=40, corner_radius=0); self.ent_nome.pack(pady=(30, 10))
        self.ent_senha = ctk.CTkEntry(frame, placeholder_text="Senha", show="*", width=280, height=40, corner_radius=0); self.ent_senha.pack(pady=10)
        ctk.CTkButton(frame, text="ENTRAR", command=self.executar_login, height=40, width=280, corner_radius=0, fg_color="#3b5998").pack(pady=(20, 30))
        ctk.CTkButton(self.root, text="Criar nova conta", fg_color="transparent", text_color="#3b5998", command=self.tela_cadastro).pack()

    def tela_cadastro(self):
        self.limpar_janela()
        ctk.CTkLabel(self.root, text="Criar Conta", font=("Tahoma", 30, "bold")).pack(pady=60)
        n = ctk.CTkEntry(self.root, placeholder_text="Escolha um usuário", width=320, height=40); n.pack(pady=10)
        s = ctk.CTkEntry(self.root, placeholder_text="Escolha uma senha", show="*", width=320, height=40); s.pack(pady=10)
        def salvar():
            user = n.get().strip()
            if user and user not in self.dados["usuarios"]:
                self.dados["usuarios"][user] = {
                    "nome": user, 
                    "senha": hashlib.sha256(s.get().encode()).hexdigest(), 
                    "amigos": [], "pedidos": [], 
                    "info": {"bio": "Olá, estou na Network!", "idade": ""}, 
                    "config": {"tema": "Azul"}, 
                    "foto": None, "status": "offline"
                }
                self.salvar_dados(); self.tela_login()
            else: messagebox.showerror("Erro", "Usuário já existe ou campo vazio.")
        ctk.CTkButton(self.root, text="CADASTRAR", command=salvar, height=40, width=320, fg_color="#3b5998").pack(pady=20)
        ctk.CTkButton(self.root, text="Voltar", fg_color="transparent", command=self.tela_login).pack()

    def executar_login(self):
        self.dados = self.carregar_dados()
        n, s = self.ent_nome.get().strip(), hashlib.sha256(self.ent_senha.get().encode()).hexdigest()
        if n in self.dados["usuarios"] and self.dados["usuarios"][n]["senha"] == s:
            self.usuario_logado = self.dados["usuarios"][n]
            self.dados["usuarios"][n]["status"] = "online"
            self.salvar_dados()
            self.tela_principal()
        else: messagebox.showerror("Erro", "Usuário ou senha incorretos.")

    def logout(self):
        if self.usuario_logado:
            self.dados["usuarios"][self.usuario_logado["nome"]]["status"] = "offline"
            self.salvar_dados()
        self.usuario_logado = None; self.tela_login()

    def tela_principal(self):
        self.limpar_janela()
        self.usuario_logado = self.dados["usuarios"][self.usuario_logado["nome"]]
        self.tema_ativo = TEMAS.get(self.usuario_logado["config"].get("tema", "Azul"), TEMAS["Azul"])
        
        topo = ctk.CTkFrame(self.root, fg_color=self.tema_ativo["primaria"], height=60, corner_radius=0); topo.pack(fill="x")
        ctk.CTkLabel(topo, text="network", font=("Tahoma", 22, "bold"), text_color="white").pack(side="left", padx=15)
        ctk.CTkButton(topo, text="Sair", width=40, fg_color="transparent", command=self.logout).pack(side="right", padx=10)
        ctk.CTkButton(topo, text="⚙️", width=40, fg_color="transparent", command=self.tela_config).pack(side="right")

        nav = ctk.CTkFrame(self.root, fg_color="transparent"); nav.pack(fill="x", pady=10, padx=20)
        self.btn_feed = ctk.CTkButton(nav, text="Mural", command=self.mostrar_feed, corner_radius=0); self.btn_feed.pack(side="left", expand=True, padx=2)
        self.btn_chat = ctk.CTkButton(nav, text="Amigos", command=self.mostrar_lista_amigos, corner_radius=0); self.btn_chat.pack(side="left", expand=True, padx=2)

        self.container = ctk.CTkScrollableFrame(self.root, fg_color="transparent"); self.container.pack(fill="both", expand=True, padx=10)
        self.mostrar_feed()

    # --- MURAL (FEED) ---
    def mostrar_feed(self, auto=False):
        self.aba_atual = "mural"
        if not auto:
            for w in self.container.winfo_children(): w.destroy()
        
        self.btn_feed.configure(fg_color=self.tema_ativo["primaria"])
        self.btn_chat.configure(fg_color=COR_CARD)

        if auto and len(self.container.winfo_children()) == len(self.dados.get("feed", [])) + 1:
            return

        box = ctk.CTkFrame(self.container, fg_color=COR_CARD, corner_radius=0, border_width=1, border_color="#3e4042"); box.pack(fill="x", pady=10)
        ent = ctk.CTkEntry(box, placeholder_text="No que está pensando?", height=35, corner_radius=0); ent.pack(fill="x", padx=10, pady=10)
        
        def publicar():
            if ent.get().strip():
                post = {"id": str(datetime.now().timestamp()), "autor": self.usuario_logado["nome"], "texto": ent.get(), "curtidas": [], "comentarios": [], "data": datetime.now().strftime("%H:%M")}
                self.dados["feed"].insert(0, post); self.salvar_dados(); self.mostrar_feed()
        ctk.CTkButton(box, text="Publicar", fg_color=self.tema_ativo["primaria"], corner_radius=0, command=publicar).pack(pady=(0, 10), padx=10, anchor="e")

        for p in self.dados.get("feed", []):
            card = ctk.CTkFrame(self.container, fg_color=COR_CARD, corner_radius=0, border_width=1, border_color="#3e4042"); card.pack(fill="x", pady=5)
            header = ctk.CTkFrame(card, fg_color="transparent"); header.pack(fill="x", padx=10, pady=5)
            ctk.CTkButton(header, text=p["autor"], font=("Tahoma", 12, "bold"), text_color=self.tema_ativo["primaria"], fg_color="transparent", width=20, command=lambda n=p["autor"]: self.ver_perfil_usuario(n)).pack(side="left")
            if p["autor"] == self.usuario_logado["nome"]:
                ctk.CTkButton(header, text="Excluir", width=40, height=20, fg_color="transparent", text_color="red", command=lambda pid=p["id"]: self.apagar_post(pid)).pack(side="right")
            
            ctk.CTkLabel(card, text=p["texto"], wraplength=350, justify="left").pack(anchor="w", padx=15, pady=10)
            
            rodape = ctk.CTkFrame(card, fg_color="transparent"); rodape.pack(fill="x", padx=10)
            ctk.CTkButton(rodape, text=f"❤️ {len(p.get('curtidas', []))}", width=50, fg_color="transparent", command=lambda pid=p["id"]: self.curtir_post(pid)).pack(side="left")
            
            f_coment = ctk.CTkFrame(card, fg_color="#1e1e1f"); f_coment.pack(fill="x", pady=5)
            for c in p.get("comentarios", []):
                ctk.CTkLabel(f_coment, text=f"{c['autor']}: {c['txt']}", font=("Tahoma", 10)).pack(anchor="w", padx=10)
            
            e_c = ctk.CTkEntry(f_coment, placeholder_text="Comentar...", height=25); e_c.pack(side="left", fill="x", expand=True, padx=5, pady=5)
            ctk.CTkButton(f_coment, text=">", width=30, command=lambda pid=p["id"], ent=e_c: self.add_comentario(pid, ent)).pack(side="right", padx=5)

    def curtir_post(self, pid):
        for p in self.dados["feed"]:
            if p["id"] == pid:
                if self.usuario_logado["nome"] in p["curtidas"]: p["curtidas"].remove(self.usuario_logado["nome"])
                else: p["curtidas"].append(self.usuario_logado["nome"])
                self.salvar_dados(); self.mostrar_feed(); break

    def add_comentario(self, pid, ent):
        txt = ent.get().strip()
        if txt:
            for p in self.dados["feed"]:
                if p["id"] == pid:
                    p.setdefault("comentarios", []).append({"autor": self.usuario_logado["nome"], "txt": txt})
                    self.salvar_dados(); self.mostrar_feed(); break

    def apagar_post(self, pid):
        self.dados["feed"] = [p for p in self.dados["feed"] if p["id"] != pid]
        self.salvar_dados(); self.mostrar_feed()

    # --- LISTA DE AMIGOS ---
    def mostrar_lista_amigos(self, auto=False):
        self.aba_atual = "amigos"
        if not auto:
            for w in self.container.winfo_children(): w.destroy()
        else: return

        self.btn_chat.configure(fg_color=self.tema_ativo["primaria"])
        self.btn_feed.configure(fg_color=COR_CARD)

        search_f = ctk.CTkFrame(self.container, fg_color=COR_CARD, corner_radius=0); search_f.pack(fill="x", pady=10)
        ent_s = ctk.CTkEntry(search_f, placeholder_text="Buscar na Network...", corner_radius=0); ent_s.pack(side="left", fill="x", expand=True, padx=10, pady=10)
        ctk.CTkButton(search_f, text="🔍", width=40, command=lambda: self.ver_perfil_usuario(ent_s.get().strip())).pack(side="right", padx=10)

        pedidos = self.usuario_logado.get("pedidos", [])
        if pedidos:
            ctk.CTkLabel(self.container, text="Pedidos de Amizade", text_color="orange").pack()
            for p in pedidos:
                pf = ctk.CTkFrame(self.container); pf.pack(fill="x", pady=2)
                ctk.CTkLabel(pf, text=p).pack(side="left", padx=10)
                ctk.CTkButton(pf, text="Aceitar", width=60, command=lambda x=p: self.aceitar_pedido(x)).pack(side="right", padx=5)

        for amigo in self.usuario_logado.get("amigos", []):
            f = ctk.CTkFrame(self.container, fg_color=COR_CARD, corner_radius=0); f.pack(fill="x", pady=2)
            ctk.CTkButton(f, text=amigo, image=self.obter_foto(amigo), compound="left", fg_color="transparent", anchor="w", command=lambda n=amigo: self.ver_perfil_usuario(n)).pack(side="left", padx=10, fill="x", expand=True)
            ctk.CTkButton(f, text="Chat", width=60, fg_color=self.tema_ativo["primaria"], command=lambda n=amigo: self.tela_chat(n)).pack(side="right", padx=10)

    # --- CHAT ---
    def tela_chat(self, amigo):
        self.limpar_janela()
        self.aba_atual = "chat"; self.amigo_chat_atual = amigo
        header = ctk.CTkFrame(self.root, fg_color=self.tema_ativo["primaria"], height=50, corner_radius=0); header.pack(fill="x")
        ctk.CTkButton(header, text="←", width=40, fg_color="transparent", command=self.tela_principal).pack(side="left", padx=10)
        ctk.CTkLabel(header, text=amigo, font=("Tahoma", 14, "bold"), text_color="white").pack(side="left")

        self.chat_scroll = ctk.CTkScrollableFrame(self.root, fg_color=COR_FUNDO); self.chat_scroll.pack(fill="both", expand=True)
        input_f = ctk.CTkFrame(self.root, fg_color=COR_CARD, height=60, corner_radius=0); input_f.pack(fill="x")
        ctk.CTkButton(input_f, text="📷", width=40, fg_color="transparent", command=lambda: self.enviar_midia(amigo, True)).pack(side="left", padx=5)
        self.ent_msg = ctk.CTkEntry(input_f, placeholder_text="Sua mensagem...", corner_radius=0); self.ent_msg.pack(side="left", fill="x", expand=True, padx=5, pady=10)
        ctk.CTkButton(input_f, text="➤", width=50, fg_color=self.tema_ativo["primaria"], command=lambda: self.enviar_midia(amigo, False)).pack(side="right", padx=5)
        self.carregar_baloes(amigo)

    def carregar_baloes(self, amigo):
        sala_id = "-".join(sorted([self.usuario_logado["nome"], amigo]))
        mensagens = self.dados.get("conversas", {}).get(sala_id, [])
        if len(self.chat_scroll.winfo_children()) == len(mensagens): return

        for w in self.chat_scroll.winfo_children(): w.destroy()
        for m in mensagens:
            eu = m["de"] == self.usuario_logado["nome"]
            f = ctk.CTkFrame(self.chat_scroll, fg_color="transparent"); f.pack(fill="x", pady=2)
            b = ctk.CTkFrame(f, fg_color=self.tema_ativo["primaria"] if eu else COR_OUTRO_BALAO, corner_radius=10)
            b.pack(side="right" if eu else "left", padx=10)
            if "imagem" in m:
                try:
                    img = ctk.CTkImage(Image.open(m["imagem"]), size=(200, 200))
                    ctk.CTkLabel(b, image=img, text="").pack(padx=5, pady=5)
                except: ctk.CTkLabel(b, text="[Erro ao carregar imagem]").pack()
            else:
                ctk.CTkLabel(b, text=m["txt"], text_color="white", wraplength=250).pack(padx=10, pady=5)
        self.root.after(100, lambda: self.chat_scroll._parent_canvas.yview_moveto(1.0))

    def enviar_midia(self, amigo, is_foto):
        sala_id = "-".join(sorted([self.usuario_logado["nome"], amigo]))
        if is_foto:
            p = filedialog.askopenfilename()
            if p: self.dados.setdefault("conversas", {}).setdefault(sala_id, []).append({"mid": str(datetime.now().timestamp()), "de": self.usuario_logado["nome"], "imagem": p})
        else:
            t = self.ent_msg.get().strip()
            if t: self.dados.setdefault("conversas", {}).setdefault(sala_id, []).append({"mid": str(datetime.now().timestamp()), "de": self.usuario_logado["nome"], "txt": t})
            self.ent_msg.delete(0, 'end')
        self.salvar_dados(); self.carregar_baloes(amigo)

    # --- PERFIL E AMIZADE ---
    def ver_perfil_usuario(self, nome_alvo):
        if nome_alvo not in self.dados["usuarios"]: return
        user = self.dados["usuarios"][nome_alvo]
        janela = ctk.CTkToplevel(self.root); janela.title(f"Perfil de {nome_alvo}"); janela.geometry("350x500"); janela.configure(fg_color=COR_CARD); janela.attributes('-topmost', True)
        
        ctk.CTkLabel(janela, image=self.obter_foto(nome_alvo, (100, 100)), text="").pack(pady=20)
        ctk.CTkLabel(janela, text=nome_alvo, font=("Tahoma", 24, "bold")).pack()
        status_cor = "#42b72a" if user.get("status") == "online" else "gray"
        ctk.CTkLabel(janela, text=f"● {user.get('status', 'offline')}", text_color=status_cor).pack()

        info_f = ctk.CTkFrame(janela, fg_color=COR_FUNDO); info_f.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(info_f, text=f"Idade: {user['info'].get('idade', 'Não informada')}").pack(pady=5)
        ctk.CTkLabel(info_f, text=user['info'].get('bio', ''), wraplength=250).pack(pady=10)

        if nome_alvo != self.usuario_logado["nome"]:
            if nome_alvo in self.usuario_logado.get("amigos", []):
                ctk.CTkButton(janela, text="Remover Amigo", fg_color="red", command=lambda: self.remover_amigo(nome_alvo, janela)).pack(pady=10)
            else:
                ctk.CTkButton(janela, text="Enviar Pedido", fg_color="#42b72a", command=lambda: self.enviar_pedido(nome_alvo, janela)).pack(pady=10)

    def enviar_pedido(self, alvo, janela):
        if self.usuario_logado["nome"] not in self.dados["usuarios"][alvo].get("pedidos", []):
            self.dados["usuarios"][alvo].setdefault("pedidos", []).append(self.usuario_logado["nome"])
            self.salvar_dados(); messagebox.showinfo("network", "Pedido enviado!"); janela.destroy()

    def aceitar_pedido(self, nome):
        self.usuario_logado["pedidos"].remove(nome)
        self.usuario_logado.setdefault("amigos", []).append(nome)
        self.dados["usuarios"][nome].setdefault("amigos", []).append(self.usuario_logado["nome"])
        self.salvar_dados(); self.mostrar_lista_amigos()

    def remover_amigo(self, alvo, janela):
        if messagebox.askyesno("Confirmar", f"Remover {alvo} da sua lista?"):
            self.usuario_logado["amigos"].remove(alvo)
            self.dados["usuarios"][alvo]["amigos"].remove(self.usuario_logado["nome"])
            self.salvar_dados(); janela.destroy(); self.mostrar_lista_amigos()

    # --- CONFIGURAÇÕES ---
    def tela_config(self):
        self.limpar_janela()
        ctk.CTkLabel(self.root, text="Configurações", font=("Tahoma", 20, "bold")).pack(pady=20)
        ebio = ctk.CTkEntry(self.root, width=300); ebio.insert(0, self.usuario_logado["info"]["bio"]); ebio.pack(pady=5)
        eidade = ctk.CTkEntry(self.root, width=300); eidade.insert(0, self.usuario_logado["info"]["idade"]); eidade.pack(pady=5)
        
        def salvar_conf():
            self.usuario_logado["info"] = {"bio": ebio.get(), "idade": eidade.get()}
            self.salvar_dados(); messagebox.showinfo("network", "Perfil atualizado!"); self.tela_principal()
            
        ctk.CTkButton(self.root, text="Salvar Perfil", fg_color="#42b72a", command=salvar_conf).pack(pady=10)
        ctk.CTkButton(self.root, text="Alterar Foto", command=self.mudar_foto).pack(pady=5)
        
        ctk.CTkLabel(self.root, text="Escolher Tema:").pack(pady=10)
        for t in TEMAS.keys():
            ctk.CTkButton(self.root, text=t, fg_color=TEMAS[t]["primaria"], command=lambda x=t: self.mudar_tema(x)).pack(pady=2)
        ctk.CTkButton(self.root, text="Voltar", command=self.tela_principal).pack(pady=20)

    def mudar_foto(self):
        p = filedialog.askopenfilename()
        if p: self.usuario_logado["foto"] = p; self.salvar_dados(); self.tela_config()

    def mudar_tema(self, t):
        self.usuario_logado["config"]["tema"] = t; self.salvar_dados(); self.tela_principal()

if __name__ == "__main__":
    app = Network()
    app.root.mainloop()