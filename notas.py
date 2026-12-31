# SPDX-License-Identifier: GPL-3.0-or-later
"""nautilus-notas: sticky notes ("post-its") on files and folders in GNOME Files (Nautilus).
Notas tipo post-it em arquivos e pastas, no gerenciador de arquivos do GNOME (Nautilus).

The note is stored on the file or folder itself (extended attribute user.xdg.comment, the
freedesktop.org standard; the color goes in user.nautilus-notas.cor), so it stays with the item
when it is renamed or moved within the same disk. Where the disk does not accept extended
attributes, it falls back to GVfs metadata.

- a banner at the top of the open folder, when the folder has a note
- the note text under the item's name, in the icon grid and in the list
- right-click: add, edit or remove the note, and "All notes…"
- a "Note" column available in list view (for sorting)

The interface is in Portuguese when the system language is Portuguese, and in English otherwise.
Identifiers and comments in the code are in Portuguese.
"""
import errno, json, os, sys, weakref

ATR, ATR_COR = 'user.xdg.comment', 'user.nautilus-notas.cor'
CORES = {'amarelo': '#f5c211', 'laranja': '#ff7800', 'rosa': '#f06292', 'roxo': '#c061cb', 'azul': '#3584e4', 'verde': '#33d17a'}
PADRAO = 'amarelo'


def _varrer_disco(raizes):
    """Processo auxiliar (--varrer): percorre as pastas e imprime, uma por linha, cada nota encontrada."""
    os.nice(10)

    def nota(caminho):
        try: texto = os.getxattr(caminho, ATR, follow_symlinks=False).decode('utf-8', 'replace').strip()
        except OSError: return
        if not texto: return
        try: cor = os.getxattr(caminho, ATR_COR, follow_symlinks=False).decode('ascii', 'replace')
        except OSError: cor = PADRAO
        print(json.dumps([caminho, texto, cor if cor in CORES else PADRAO, os.path.isdir(caminho)]), flush=True)
    for raiz in raizes:
        nota(raiz)
        for pasta, subpastas, arquivos in os.walk(raiz):
            subpastas.sort(key=str.casefold); arquivos.sort(key=str.casefold)
            for nome in subpastas + arquivos: nota(os.path.join(pasta, nome))
            subpastas[:] = [x for x in subpastas if not x.startswith('.') and x not in ('snap', 'node_modules', 'lost+found')]


if __name__ == '__main__':
    if sys.argv[1:2] == ['--varrer']: _varrer_disco(sys.argv[2:])
    sys.exit(0)

import gi
gi.require_version('Gtk', '4.0'); gi.require_version('Adw', '1')
from gi.repository import Adw, Gdk, Gio, GLib, GObject, Gtk, Nautilus, Pango

# --- idioma: português quando o sistema está em português; inglês em qualquer outro caso
EM_PORTUGUES = (GLib.get_language_names() or ['C'])[0].lower().startswith('pt')
INGLES = {
    'Amarelo': 'Yellow', 'Laranja': 'Orange', 'Rosa': 'Pink', 'Roxo': 'Purple', 'Azul': 'Blue', 'Verde': 'Green',
    'A nota ficou longa demais (o limite é de umas 3.000 letras).': 'The note is too long (the limit is about 3,000 characters).',
    'Sem permissão para gravar a nota neste item.': 'No permission to save a note on this item.',
    'Não foi possível gravar a nota ({}).': 'Could not save the note ({}).',
    'Pasta pessoal': 'Home',
    'Nota': 'Note',
    'Editar nota': 'Edit note',
    'Abrir a pasta': 'Open the folder',
    'Mostrar o arquivo na pasta dele': 'Show the file in its folder',
    'Cancelar': 'Cancel',
    'Salvar': 'Save',
    'Remover nota': 'Remove note',
    'Enter salva  ·  Shift+Enter quebra a linha  ·  Esc cancela': 'Enter saves  ·  Shift+Enter adds a line break  ·  Esc cancels',
    'Todas as notas': 'All notes',
    'Todas as notas…': 'All notes…',
    'Nenhuma nota aqui.': 'No notes here.',
    'Buscar no texto das notas e nos nomes': 'Search note text and names',
    'Todas': 'All',
    'Nenhuma nota encontrada.': 'No notes found.',
    '1 nota.': '1 note.',
    '{} notas.': '{} notes.',
    'Procurando notas…': 'Looking for notes…',
    'Não foi possível procurar as notas.': 'Could not look for notes.',
    'Post-it do arquivo ou da pasta': 'Sticky note of the file or folder',
    'Adicionar nota…': 'Add note…',
    'Editar nota…': 'Edit note…',
    'Adicionar nota à pasta…': 'Add note to folder…',
    'Editar nota da pasta…': 'Edit folder note…',
}


def T(texto):
    """O texto da interface no idioma do sistema."""
    return texto if EM_PORTUGUES else INGLES.get(texto, texto)


PYTHON = '/usr/bin/python3' if os.path.exists('/usr/bin/python3') else (GLib.find_program_in_path('python3') or 'python3')

META, META_COR = 'metadata::annotation', 'metadata::nautilus-notas-cor'
COLUNA, ICONE, LIMITE, LIGADA = 'notas_nota', 'nota-post-it', 3000, 'notas-ligada'
SEM_SUPORTE = (errno.ENOTSUP, errno.EOPNOTSUPP)
PARAR = ('GtkGridView', 'GtkColumnView', 'GtkListView')  # não entra no conteúdo das pastas
CELULAS = {'NautilusGridCell': 'icon-ui-labels-box', 'NautilusNameCell': 'column-name-labels-box'}
CSS = '''
#nota-da-pasta { padding: 9px 12px; border-bottom: 1px solid alpha(currentColor, 0.12); }
.nota-etiqueta { margin-top: 3px; padding: 2px 6px; border-radius: 5px; font-size: 0.82em; }
.nota-cartao { padding: 4px 8px; border-radius: 6px; }
.nota-amostra { min-width: 20px; min-height: 20px; border-radius: 10px; }
button.nota-cor { padding: 5px; min-width: 0; min-height: 0; }
button.nota-cor:checked { box-shadow: inset 0 0 0 2px currentColor; }
''' + ''.join(f'.nota-{n} {{ background-color: alpha({c}, 0.2); }} .amostra-{n} {{ background-color: {c}; }}\n'
              for n, c in CORES.items())


def _aviso(e):
    print('notas:', type(e).__name__, e, file=sys.stderr)


def _ler(caminho, atr, meta):
    try:
        return os.getxattr(caminho, atr).decode('utf-8', 'replace').strip()
    except OSError as e:
        if e.errno not in SEM_SUPORTE: return ''
    try:
        i = Gio.File.new_for_path(caminho).query_info(meta, Gio.FileQueryInfoFlags.NONE, None)
        return (i.get_attribute_string(meta) or '').strip()
    except GLib.Error:
        return ''


def _gravar(caminho, atr, meta, dados):
    try:
        if dados: os.setxattr(caminho, atr, dados)
        else:
            try: os.removexattr(caminho, atr)
            except OSError as e:
                if e.errno != errno.ENODATA: raise
    except OSError as e:
        if e.errno not in SEM_SUPORTE: raise
        f = Gio.File.new_for_path(caminho)
        if dados: f.set_attribute_string(meta, dados.decode(), Gio.FileQueryInfoFlags.NONE, None)
        else: f.set_attribute(meta, Gio.FileAttributeType.INVALID, None, Gio.FileQueryInfoFlags.NONE, None)


def ler(caminho):
    return _ler(caminho, ATR, META)


def ler_cor(caminho):
    cor = _ler(caminho, ATR_COR, META_COR)
    return cor if cor in CORES else PADRAO


def icone(cor):
    return ICONE if cor == PADRAO else f'{ICONE}-{cor}'


def gravar(caminho, texto, cor=PADRAO):
    """Grava a nota (texto vazio remove). Devolve None se deu certo, ou a mensagem de erro."""
    dados = texto.strip().encode()
    if len(dados) > LIMITE: return T('A nota ficou longa demais (o limite é de umas 3.000 letras).')
    try:
        _gravar(caminho, ATR, META, dados)
        _gravar(caminho, ATR_COR, META_COR, cor.encode() if dados and cor in CORES and cor != PADRAO else b'')
    except PermissionError:
        return T('Sem permissão para gravar a nota neste item.')
    except (OSError, GLib.Error) as e:
        return T('Não foi possível gravar a nota ({}).').format(getattr(e, "strerror", None) or getattr(e, "message", e))


def _raizes():
    """Onde procurar notas: a pasta pessoal e os discos externos conectados."""
    r = [GLib.get_home_dir()]
    for base in ('/media', '/run/media'):
        d = os.path.join(base, GLib.get_user_name())
        try: r += [os.path.join(d, x) for x in sorted(os.listdir(d))]
        except OSError: pass
    return r


def _onde(caminho):
    casa, pasta = GLib.get_home_dir(), os.path.dirname(caminho)
    if pasta == casa or pasta.startswith(casa + '/'): pasta = T('Pasta pessoal') + pasta[len(casa):]
    return GLib.filename_display_name(pasta)


def _mostrou(bus, res):
    try: bus.call_finish(res)
    except GLib.Error as e: _aviso(e)


def _mostrar(caminho, pasta):
    """Abre a pasta (ou a pasta onde o arquivo está, com ele selecionado) no gerenciador."""
    try:
        Gio.bus_get_sync(Gio.BusType.SESSION, None).call(
            'org.freedesktop.FileManager1', '/org/freedesktop/FileManager1', 'org.freedesktop.FileManager1',
            'ShowFolders' if pasta else 'ShowItems',
            GLib.Variant('(ass)', ([Gio.File.new_for_path(caminho).get_uri()], '')),
            None, Gio.DBusCallFlags.NONE, -1, None, _mostrou)
    except GLib.Error as e:
        _aviso(e)


def _pintar(w, cor):
    for n in CORES: w.remove_css_class('nota-' + n)
    w.add_css_class('nota-' + cor)


def _filhos(w):
    c = w.get_first_child()
    while c is not None:
        yield c
        c = c.get_next_sibling()


def _achar(raiz, nomes, dentro_das_abas=False, nivel=0):
    """Widgets dos tipos pedidos, por nome do tipo. Nunca entra na lista de arquivos em si."""
    for c in _filhos(raiz):
        nome = c.__gtype__.name
        if nome in nomes: yield nome, c
        if nome in PARAR or nivel >= 30 or (nome == 'NautilusWindowSlot' and not dentro_das_abas): continue
        yield from _achar(c, nomes, dentro_das_abas, nivel + 1)


def _descendentes(raiz, nome, niveis):
    for c in _filhos(raiz):
        if c.__gtype__.name == nome: yield c
        elif niveis > 1: yield from _descendentes(c, nome, niveis - 1)


def _caixa(raiz, classe, niveis):
    for c in _filhos(raiz):
        if isinstance(c, Gtk.Box) and c.has_css_class(classe): return c
        achada = _caixa(c, classe, niveis - 1) if niveis > 1 else None
        if achada is not None: return achada


class Faixa(Gtk.Box):
    """O post-it da pasta aberta."""
    def __init__(self, dono):
        super().__init__(name='nota-da-pasta', spacing=10, visible=False)
        self.dono, self.caminho = dono, None
        self.icone = Gtk.Image(icon_name=ICONE, pixel_size=20, valign=Gtk.Align.START)
        self.append(self.icone)
        self.texto = Gtk.Label(xalign=0, hexpand=True, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR,
                               lines=6, ellipsize=Pango.EllipsizeMode.END)
        self.append(self.texto)
        b = Gtk.Button(icon_name='document-edit-symbolic', tooltip_text=T('Editar nota'),
                       valign=Gtk.Align.START, css_classes=['flat'])
        eu = weakref.ref(self)  # sem referência circular: a faixa some junto com a aba
        b.connect('clicked', lambda _b: eu() is not None and eu().dono.editar(eu().caminho))
        self.append(b)

    def mostrar(self, local):
        self.caminho = local.get_path() if local is not None else None
        nota = ler(self.caminho) if self.caminho else ''
        if nota:
            cor = ler_cor(self.caminho)
            _pintar(self, cor); self.icone.set_from_icon_name(icone(cor))
        self.texto.set_label(nota)
        self.texto.set_tooltip_text(nota if len(nota) > 400 or nota.count('\n') > 5 else None)
        self.set_visible(bool(nota))


class Etiqueta(Gtk.Label):
    """O post-it embaixo do nome de um arquivo ou pasta (centralizado na grade, à esquerda na lista)."""
    def __init__(self, em_lista=False):
        super().__init__(visible=False, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR,
                         ellipsize=Pango.EllipsizeMode.END, css_classes=['nota-etiqueta'],
                         lines=2 if em_lista else 3, max_width_chars=70 if em_lista else -1,
                         xalign=0 if em_lista else 0.5,
                         justify=Gtk.Justification.LEFT if em_lista else Gtk.Justification.CENTER,
                         halign=Gtk.Align.START if em_lista else Gtk.Align.CENTER)
        self.caminho = None

    def ligar(self, item):
        caminho = None
        try:
            arquivo = item.get_property('file') if item is not None else None
            local = arquivo.get_location() if arquivo is not None else None
            caminho = local.get_path() if local is not None else None
        except Exception as e:
            _aviso(e)
        self.caminho = caminho
        self.mostrar()

    def mostrar(self):
        nota = ler(self.caminho) if self.caminho else ''
        if nota:
            _pintar(self, ler_cor(self.caminho))
            self.set_label(' '.join(nota.split())); self.set_tooltip_text(nota)
        self.set_visible(bool(nota))


class Linha(Gtk.ListBoxRow):
    """Uma nota na janela "Todas as notas"."""
    def __init__(self, dono, caminho, texto, cor, pasta):
        super().__init__()
        self.caminho, self.cor, self.pasta = caminho, cor, pasta
        nome = GLib.filename_display_basename(caminho)
        self.chave = f'{texto}\n{nome}'.casefold()
        nota = Gtk.Label(label=texto, xalign=0, halign=Gtk.Align.START, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR,
                         lines=4, ellipsize=Pango.EllipsizeMode.END, css_classes=['nota-cartao', 'nota-' + cor])
        titulo = Gtk.Box(spacing=6)
        titulo.append(Gtk.Image(icon_name='folder-symbolic' if pasta else 'text-x-generic-symbolic'))
        titulo.append(Gtk.Label(label=nome, xalign=0, ellipsize=Pango.EllipsizeMode.MIDDLE, css_classes=['heading']))
        coluna = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5, hexpand=True)
        for w in (nota, titulo, Gtk.Label(label=_onde(caminho), xalign=0, ellipsize=Pango.EllipsizeMode.START,
                                          css_classes=['caption', 'dim-label'])):
            coluna.append(w)
        lapis = Gtk.Button(icon_name='document-edit-symbolic', tooltip_text=T('Editar nota'), valign=Gtk.Align.CENTER,
                           css_classes=['flat'])
        lapis.connect('clicked', lambda _b: dono.editar(caminho))
        caixa = Gtk.Box(spacing=12, margin_top=10, margin_bottom=10, margin_start=12, margin_end=8)
        caixa.append(coluna); caixa.append(lapis)
        self.set_child(caixa)
        self.set_tooltip_text(T('Abrir a pasta') if pasta else T('Mostrar o arquivo na pasta dele'))


class Notas(GObject.GObject, Nautilus.ColumnProvider, Nautilus.InfoProvider, Nautilus.MenuProvider):
    def __init__(self):
        super().__init__()
        self.faixas, self.etiquetas, self.pedido, self.recarregar = weakref.WeakSet(), weakref.WeakSet(), False, None
        GLib.idle_add(self._preparar)

    # --- faixa da pasta: acompanha cada aba de cada janela
    def _preparar(self):
        try:
            app = Gio.Application.get_default()
            if isinstance(app, Gtk.Application):
                p = Gtk.CssProvider(); p.load_from_string(CSS)
                Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), p,
                                                          Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
                app.connect('window-added', lambda _a, w: self._janela(w))
                for w in app.get_windows(): self._janela(w)
        except Exception as e:
            _aviso(e)
        return False

    def _janela(self, w):
        w.connect('map', lambda j: GLib.idle_add(self._varrer, j, False))
        GLib.idle_add(self._varrer, w, True)

    def _varrer(self, w, ligar_abas):
        try:
            for nome, c in _achar(w, ('NautilusWindowSlot', 'AdwTabView')):
                if nome == 'NautilusWindowSlot': self._slot(c)
                elif ligar_abas: c.connect('page-attached', lambda _v, pag, _n: self._slot(pag.get_child()))
        except Exception as e:
            _aviso(e)
        return False

    def _slot(self, slot):
        try:
            self._pedir()
            if slot is None or slot.__gtype__.name != 'NautilusWindowSlot': return
            pilha = slot.get_child()
            vbox = next((c for c in _filhos(pilha) if isinstance(c, Gtk.Box)
                         and c.get_orientation() == Gtk.Orientation.VERTICAL), None) if pilha else None
            if vbox is None or any(isinstance(c, Faixa) for c in _filhos(vbox)): return
            faixa = Faixa(self)
            vbox.insert_child_after(faixa, vbox.get_first_child())
            self.faixas.add(faixa)
            slot.connect('notify::location', lambda s, _p: (faixa.mostrar(s.get_property('location')), self._pedir()))
            faixa.mostrar(slot.get_property('location'))
        except Exception as e:
            _aviso(e)

    # --- etiquetas: acha cada grade de ícones e cada lista, e acompanha as células delas
    def _pedir(self):
        if self.pedido: return
        self.pedido = True
        GLib.timeout_add(120, self._visoes, True)

    def _visoes(self, de_novo):
        if de_novo: GLib.timeout_add(600, self._visoes, False)  # a visão pode ser montada um pouco depois
        else: self.pedido = False
        try:
            app = Gio.Application.get_default()
            nova = lambda _f, linha: self._celula(linha.get_child())
            for w in app.get_windows() if isinstance(app, Gtk.Application) else ():
                for nome, c in _achar(w, ('NautilusFilesView', 'GtkGridView', 'GtkColumnView'), True):
                    if c.has_css_class(LIGADA): continue
                    if nome == 'NautilusFilesView':   # trocar entre lista e grade monta outra visão aqui dentro
                        sobre = c.get_child()
                        if isinstance(sobre, Gtk.Overlay):
                            c.add_css_class(LIGADA)
                            sobre.connect('notify::child', lambda *_a: self._pedir())
                    elif nome == 'GtkGridView':
                        fabrica = c.get_factory()
                        if fabrica is None: continue
                        c.add_css_class(LIGADA)
                        fabrica.connect('setup', nova)
                        for filho in list(_filhos(c)): self._celula(filho.get_first_child())
                    else:   # lista: a célula do nome fica na fábrica de uma das colunas
                        colunas = c.get_columns()
                        c.add_css_class(LIGADA)
                        for i in range(colunas.get_n_items()):
                            fabrica = colunas.get_item(i).get_factory()
                            if fabrica is not None: fabrica.connect('setup', nova)
                        for celula in list(_descendentes(c, 'NautilusNameCell', 6)): self._celula(celula)
        except Exception as e:
            _aviso(e)
        return False

    def _celula(self, celula):
        try:
            tipo = celula.__gtype__.name if celula is not None else None
            if tipo not in CELULAS: return
            caixa = _caixa(celula, CELULAS[tipo], 4)
            if caixa is None or any(isinstance(c, Etiqueta) for c in _filhos(caixa)): return
            et = Etiqueta(em_lista=(tipo == 'NautilusNameCell'))
            caixa.append(et)
            self.etiquetas.add(et)
            celula.connect('notify::item', lambda c, _p: et.ligar(c.get_property('item')))
            et.ligar(celula.get_property('item'))
        except Exception as e:
            _aviso(e)

    # --- depois de gravar: atualiza coluna, faixa, etiquetas e a janela de todas as notas
    def atualizar(self, caminho):
        local = Gio.File.new_for_path(caminho)
        f = Nautilus.FileInfo.lookup_for_uri(local.get_uri())
        if f is not None: f.invalidate_extension_info()
        for faixa in list(self.faixas):
            if faixa.caminho == caminho: faixa.mostrar(local)
        for et in list(self.etiquetas):
            if et.caminho == caminho: et.mostrar()
        if self.recarregar is not None: self.recarregar()

    # --- janelinha de edição
    def editar(self, caminho):
        if not caminho: return
        app = Gio.Application.get_default()
        atual, escolha = ler(caminho), [ler_cor(caminho)]
        d = Adw.Dialog(title=T('Nota'), content_width=480)
        barra = Adw.HeaderBar(show_start_title_buttons=False, show_end_title_buttons=False,
                              title_widget=Adw.WindowTitle(title=T('Nota'), subtitle=GLib.filename_display_basename(caminho)))
        cancelar, salvar = Gtk.Button(label=T('Cancelar')), Gtk.Button(label=T('Salvar'), css_classes=['suggested-action'])
        barra.pack_start(cancelar); barra.pack_end(salvar)
        campo = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, accepts_tab=False, top_margin=12,
                             bottom_margin=12, left_margin=12, right_margin=12)
        buf = campo.get_buffer(); buf.set_text(atual)
        rolagem = Gtk.ScrolledWindow(child=campo, min_content_height=150, css_classes=['card'],
                                     hscrollbar_policy=Gtk.PolicyType.NEVER, overflow=Gtk.Overflow.HIDDEN)
        _pintar(rolagem, escolha[0])
        erro = Gtk.Label(xalign=0, wrap=True, visible=False, css_classes=['error'])

        def concluir(texto):
            falha = gravar(caminho, texto, escolha[0])
            if falha:
                erro.set_label(falha); erro.set_visible(True)
            else:
                d.close(); self.atualizar(caminho)
        do_campo = lambda: buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False)
        salvar.connect('clicked', lambda _b: concluir(do_campo()))
        cancelar.connect('clicked', lambda _b: d.close())

        # Enter salva, Shift+Enter quebra a linha (Esc já fecha a janelinha sem salvar)
        def tecla(_c, valor, _codigo, estado):
            if valor not in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_ISO_Enter): return False
            if estado & Gdk.ModifierType.SHIFT_MASK:
                buf.delete_selection(True, True); buf.insert_at_cursor('\n')
                campo.scroll_mark_onscreen(buf.get_insert())
            else:
                concluir(do_campo())
            return True
        teclas = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        teclas.connect('key-pressed', tecla); campo.add_controller(teclas)

        # cores do post-it
        def escolher(botao, nome):
            if botao.get_active():
                escolha[0] = nome; _pintar(rolagem, nome); campo.grab_focus()
        linha, grupo = Gtk.Box(spacing=4), None
        for nome in CORES:
            b = Gtk.ToggleButton(child=Gtk.Box(css_classes=['nota-amostra', 'amostra-' + nome]),
                                 tooltip_text=T(nome.capitalize()), active=(nome == escolha[0]),
                                 css_classes=['nota-cor', 'flat', 'circular'])
            if grupo is None: grupo = b
            else: b.set_group(grupo)
            b.connect('toggled', escolher, nome)
            linha.append(b)
        if atual:
            remover = Gtk.Button(label=T('Remover nota'), halign=Gtk.Align.END, hexpand=True, css_classes=['destructive-action'])
            remover.connect('clicked', lambda _b: concluir(''))
            linha.append(remover)

        corpo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=12, margin_bottom=12,
                        margin_start=12, margin_end=12)
        for w in (rolagem, linha, erro, Gtk.Label(label=T('Enter salva  ·  Shift+Enter quebra a linha  ·  Esc cancela'),
                                                  xalign=0, wrap=True, css_classes=['caption', 'dim-label'])):
            corpo.append(w)
        tela = Adw.ToolbarView(content=corpo); tela.add_top_bar(barra)
        d.set_child(tela); d.set_focus(campo)
        # depois de fechada, desmonta o conteúdo para a memória ser liberada
        d.connect('closed', lambda dlg: GLib.timeout_add_seconds(2, lambda: dlg.set_child(None) and False))
        d.present(app.get_active_window() if isinstance(app, Gtk.Application) else None)

    # --- janela "Todas as notas": procura no disco, filtra por cor e por texto
    def painel(self):
        app = Gio.Application.get_default()
        estado = {'cor': None, 'busca': '', 'proc': None, 'n': 0}
        d = Adw.Dialog(title=T('Todas as notas'), content_width=700, content_height=660)
        lista = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, valign=Gtk.Align.START, css_classes=['boxed-list'],
                            margin_top=2, margin_bottom=2, margin_start=2, margin_end=2)
        lista.set_placeholder(Gtk.Label(label=T('Nenhuma nota aqui.'), margin_top=24, margin_bottom=24, css_classes=['dim-label']))
        lista.set_filter_func(lambda l: estado['cor'] in (None, l.cor) and estado['busca'] in l.chave)
        situacao = Gtk.Label(xalign=0, css_classes=['caption', 'dim-label'])
        busca = Gtk.SearchEntry(placeholder_text=T('Buscar no texto das notas e nos nomes'))

        def buscou(entrada):
            estado['busca'] = entrada.get_text().strip().casefold(); lista.invalidate_filter()
        busca.connect('search-changed', buscou)

        def filtrar(botao, cor):
            if botao.get_active():
                estado['cor'] = cor; lista.invalidate_filter()
        cores = Gtk.Box(spacing=4)
        todas = Gtk.ToggleButton(label=T('Todas'), active=True, css_classes=['flat'])
        todas.connect('toggled', filtrar, None); cores.append(todas)
        for nome in CORES:
            b = Gtk.ToggleButton(child=Gtk.Box(css_classes=['nota-amostra', 'amostra-' + nome]),
                                 tooltip_text=T(nome.capitalize()), css_classes=['nota-cor', 'flat', 'circular'])
            b.set_group(todas); b.connect('toggled', filtrar, nome); cores.append(b)

        def terminou(proc):
            estado['proc'] = None
            n = estado['n']
            situacao.set_label(T('Nenhuma nota encontrada.') if n == 0 else T('1 nota.') if n == 1 else T('{} notas.').format(n))

        def carregar():
            if estado['proc'] is not None: estado['proc'].force_exit()
            lista.remove_all(); estado['n'] = 0; situacao.set_label(T('Procurando notas…'))
            try:
                proc = Gio.Subprocess.new([PYTHON, '-I', os.path.realpath(__file__), '--varrer', *_raizes()],
                                          Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE)
            except GLib.Error as e:
                estado['proc'] = None; situacao.set_label(T('Não foi possível procurar as notas.')); _aviso(e)
                return
            estado['proc'] = proc
            fluxo = Gio.DataInputStream.new(proc.get_stdout_pipe())

            def chegou(f, res):
                try: dados = f.read_line_finish_utf8(res)[0]
                except GLib.Error: dados = None
                if estado['proc'] is not proc: return   # busca antiga, ou janela já fechada
                if not dados: return terminou(proc)     # fim da saída do auxiliar
                try:
                    caminho, texto, cor, pasta = json.loads(dados)
                    lista.append(Linha(self, caminho, texto, cor if cor in CORES else PADRAO, bool(pasta)))
                    estado['n'] += 1
                except (ValueError, TypeError) as e:
                    _aviso(e)
                f.read_line_async(GLib.PRIORITY_DEFAULT, None, chegou)
            fluxo.read_line_async(GLib.PRIORITY_DEFAULT, None, chegou)

        def ativou(_l, linha):
            d.close(); _mostrar(linha.caminho, linha.pasta)
        lista.connect('row-activated', ativou)

        def fechou(dlg):
            if estado['proc'] is not None: estado['proc'].force_exit()
            estado['proc'], self.recarregar = None, None
            GLib.timeout_add_seconds(2, lambda: dlg.set_child(None) and False)
        d.connect('closed', fechou)

        corpo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=6, margin_bottom=12,
                        margin_start=12, margin_end=12)
        for w in (busca, cores, Gtk.ScrolledWindow(child=lista, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER), situacao):
            corpo.append(w)
        tela = Adw.ToolbarView(content=corpo); tela.add_top_bar(Adw.HeaderBar())
        d.set_child(tela); d.set_focus(busca)
        self.recarregar = carregar
        carregar()
        d.present(app.get_active_window() if isinstance(app, Gtk.Application) else None)

    # --- interface com o Nautilus
    def get_columns(self):
        return (Nautilus.Column(name=COLUNA, attribute=COLUNA, label=T('Nota'),
                                description=T('Post-it do arquivo ou da pasta')),)

    def update_file_info(self, f):
        try:
            self._pedir()
            nota = ''
            if f.get_uri_scheme() == 'file':
                caminho = f.get_location().get_path()
                if caminho: nota = ler(caminho)
            f.add_string_attribute(COLUNA, ' '.join(nota.split())[:300])
        except Exception as e:
            _aviso(e)
        return Nautilus.OperationResult.COMPLETE

    def _itens(self, f, nome, rotulos):
        itens = []
        try:
            self._pedir()
            caminho = f.get_location().get_path() if f.get_uri_scheme() == 'file' else None
            if caminho:
                item = Nautilus.MenuItem(name=nome, label=rotulos[bool(ler(caminho))])
                item.connect('activate', lambda _i: self.editar(caminho))
                itens.append(item)
            todas = Nautilus.MenuItem(name='Notas::todas', label=T('Todas as notas…'))
            todas.connect('activate', lambda _i: self.painel())
            itens.append(todas)
        except Exception as e:
            _aviso(e)
        return itens

    def get_file_items(self, files):
        return self._itens(files[0], 'Notas::item', (T('Adicionar nota…'), T('Editar nota…'))) if len(files) == 1 else []

    def get_background_items(self, pasta):
        return self._itens(pasta, 'Notas::pasta', (T('Adicionar nota à pasta…'), T('Editar nota da pasta…')))
