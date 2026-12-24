# Site Mil Tecidos

Site estático, sem WordPress e sem plugins: HTML, CSS e JavaScript puros, gerados por um script em Python. Carrega rápido, não precisa de banco de dados e roda em qualquer hospedagem.

## Ver o site no computador

Abra `dist/index.html` no navegador (Chrome, Edge, Safari ou Firefox). As fotos vêm do site atual (miltecidos.com.br), por isso é preciso estar conectado à internet.

## Estrutura

```
build.py               gera o site (pasta dist/)
src/dados/loja.json    endereço, telefones, horários, redes, ano de fundação
src/dados/catalogo.json  produtos: modelos, cortinas prontas, tecidos, acessórios, Festa Junina
src/dados/simulador.json tecidos, forros, barras, trilhos, cores e regras de cálculo do simulador
src/assets/css/site.css  visual do site
src/assets/js/app.js     menu, busca, lista de orçamento, filtros, galeria
src/assets/js/simulador.js  simulador de cortina
tools/otimizar-imagens.py   baixa e comprime as fotos para o novo servidor
dist/                  o site pronto para publicar (gerado, não edite à mão)
```

## Mudar algo

1. Edite o arquivo de dados em `src/dados/` (são arquivos de texto: abra no Bloco de Notas ou VS Code).
2. Rode `python build.py` (Python 3, nada para instalar).
3. Publique de novo a pasta `dist/`.

Exemplos: mudar o horário, adicionar um tecido novo (copie um item em `catalogo.json`, mude `id`, `nome`, `img` e `desc`).

## Antes de publicar: confirme

- **Sem preços:** o simulador não mostra valores. O cliente monta a cortina e envia o resumo (medidas, modelo, tecido, metros aproximados, forro, barra, trilho) pelo WhatsApp, e o valor é negociado no atendimento. Se um dia quiser mostrar preços, veja a observação no começo de `simulador.json`.
- **Largura dos rolos e fatores de franzido** (`simulador.json`): confira com a costureira, porque são eles que calculam os metros de tecido.
- **Horários** (`loja.json`): são de exemplo e por isso não aparecem no site. Depois de corrigir, mude para `"horariosConfirmados": true` e eles voltam ao topo, ao contato e ao rodapé.
- **Ano de fundação** (`loja.json`, 1994): o site calcula os anos sozinho (hoje mostra 32).
- **Bairro**: o texto antigo dizia "Capão Raso" e o endereço diz "Novo Mundo". O site usa Novo Mundo.
- **Nomes repetidos** no site antigo (3 "Voil Bordado", 3 "Cortina Cozinha") viraram I, II e III. Dê nomes reais se quiser.
- **Política de privacidade**: texto básico, revise com quem cuida da parte jurídica.

## Publicar

Qualquer hospedagem de site estático serve. Envie **o conteúdo da pasta `dist/`** para a raiz do site:

- **Hospedagem comum (Hostinger, HostGator, Locaweb...)**: pelo gerenciador de arquivos ou FTP, na pasta `public_html`. O arquivo `.htaccess` já cuida de endereços sem `.html`, da página 404, de cache e dos redirecionamentos do site antigo.
- **Netlify ou Cloudflare Pages** (grátis): arraste a pasta `dist/`. O arquivo `_redirects` cuida dos endereços antigos.

### GitHub Pages (grátis)

No plano gratuito, o repositório precisa ser **público**.

**Jeito simples (sem automação):** crie um repositório, clique em *Add file → Upload files* e arraste **o conteúdo da pasta `dist/`** (a pasta `produto` inteira e os outros arquivos). Depois vá em *Settings → Pages → Build and deployment*, escolha *Deploy from a branch*, branch `main`, pasta `/ (root)`, e salve. Em 1 ou 2 minutos o site abre em `https://SEU-USUARIO.github.io/NOME-DO-REPOSITORIO/`. Para atualizar, rode `python build.py` e suba os arquivos de `dist/` de novo.

**Jeito automático (recomendado):** suba **o projeto inteiro** (`build.py`, `src/`, `tools/`, `.github/` e este arquivo; a pasta `dist/` não precisa). Em *Settings → Pages*, escolha *Source: GitHub Actions*. A partir daí, toda vez que alguém editar um arquivo pelo próprio site do GitHub (por exemplo, um tecido em `src/dados/catalogo.json`), o site é gerado e publicado sozinho em cerca de 1 minuto, sem precisar de Python no computador. Se a pasta `.github` não subir junto, crie o arquivo pelo GitHub em *Add file → Create new file* com o nome `.github/workflows/publicar.yml` e cole o conteúdo do arquivo de mesmo nome deste projeto.

**Site oficial:** use o GitHub Pages só para mostrar e testar. As regras dele não permitem hospedar o site de um negócio. O domínio e o e-mail da loja estão na Hostinger: publique lá.

### Hostinger (site oficial)

1. Faça um backup do site atual (arquivos e banco de dados).
2. No Gerenciador de Arquivos, crie uma pasta `site-antigo` **fora** da `public_html` e mova para ela tudo o que está na `public_html`, **menos** a pasta `wp-content/uploads` (as fotos do site novo vêm dela).
3. Envie o conteúdo da pasta `dist/` (ou o zip pronto) para a `public_html` e extraia ali. O `index.html` e o `.htaccess` têm que ficar direto dentro da `public_html`.
4. Não mexa no DNS nem nos registros de e-mail.
5. Para voltar atrás, apague os arquivos novos e mova os da `site-antigo` de volta.

### Fotos: atenção ao trocar o WordPress

Hoje as fotos são carregadas de `miltecidos.com.br/wp-content/uploads/`. Se o WordPress for apagado, elas somem. Antes de desligar o site antigo:

```
pip install pillow
python tools/otimizar-imagens.py
```

Depois, em `src/dados/loja.json`, troque `"imagensBase"` para `"/img/"` e rode `python build.py`. As fotos passam a ficar no próprio site, comprimidas. Com `/img/`, o site só mostra as fotos quando está publicado num servidor, e não ao abrir o arquivo direto no computador.

## Recursos

- Home da loja inteira: tecidos a metro, cortinas, cama, mesa e banho e acessórios, com a coleção de Festa Junina aparecendo só na temporada.
- Simulador "Monte sua cortina" em 6 passos: medidas, modelo, tecido e cor, forro e barra, trilho e finalização. Tem desenho em escala com controle de abrir e fechar a cortina, cálculo aproximado de metros de tecido, troca automática de trilho incompatível e envio do resumo pelo WhatsApp, sem preços.
- Lista de orçamento: junta várias cortinas e produtos num pedido só e envia pelo WhatsApp ou por e-mail. Fica salva no navegador.
- Busca instantânea (Ctrl+K ou /) em todos os produtos.
- Filtros por grupo nas páginas de tecidos, acessórios, cortinas prontas e Festa Junina.
- Uma página para cada produto, com dados estruturados para o Google, mapa do site (`sitemap.xml`) e redirecionamentos dos endereços antigos.
- Transições suaves entre páginas e pré-carregamento da próxima página (Chrome e Edge), animações leves ao rolar, mapa carregado só ao clicar.
- O link de Festa Junina aparece no menu só de abril a julho (ajuste em `festaJuninaMeses`).
