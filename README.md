# Central — multimídia leve para tablets antigos

Transforma um iPad antigo (feito e testado num **iPad mini de 1ª geração, iOS 9.3.5**) numa central para o carro:
mapa com GPS e navegação, rádios, podcasts, notícias e tempo. É um site comum, sem instalação e sem bibliotecas pesadas.

**Abrir no tablet:** https://andrececere.github.io/CentralIpadmini/

Depois, no Safari: **Compartilhar → Adicionar à Tela de Início** para abrir em tela cheia.

## O que funciona logo de cara (sem configurar nada)

- 🗺 Mapa com sua posição e velocímetro (precisa de iPad com GPS, como os modelos com chip de celular)
- 📻 Rádios ao vivo, com busca e favoritas (mais de 1.500 rádios brasileiras)
- 🎙 Podcasts, com busca, assinaturas e “continuar de onde parou”
- 📺 TV ao vivo (canais gratuitos em português) — e dá para adicionar as suas próprias listas de canais (.m3u) ou conectar um provedor Xtream, veja abaixo
- ▶️ YouTube (só em aparelhos novos) — vídeos e lives que você adicionar, veja abaixo

### Suas próprias listas de TV (.m3u)

Na aba **TV → Minhas listas**, você pode adicionar canais de uma lista sua:

1. Cole o endereço da lista (termina em `.m3u`) e toque em **Buscar lista**.
2. Se não der para ler o endereço (alguns sites não deixam), copie o conteúdo da lista, cole no campo de texto e toque em **Salvar lista colada**.

Os canais da lista aparecem com a busca e a ★ funcionando igual aos canais oficiais. Só use listas suas ou gratuitas e legais. Limites para não pesar no iPad antigo: no máximo **3 listas** e **500 canais por lista** (se passar, só os 500 primeiros são salvos). Alguns canais podem não abrir no iPad antigo, dependendo do formato do vídeo — nesse caso, o canal aparece apagado com o aviso “pode não abrir neste aparelho”.

### Xtream Codes (TV ao vivo por categoria)

Na aba **TV → Minhas listas**, na parte do Xtream, dá para conectar o provedor de IPTV pela API dele, sem baixar a lista inteira (listas muito grandes, com centenas de milhares de canais, não entram como arquivo .m3u):

1. Pergunte ao provedor o endereço, o usuário e a senha (ele informa os três).
2. Cole os três na parte do Xtream e toque em **Conectar**.
3. Toque numa categoria para salvar os canais dela como uma lista ("Xtream: <nome da categoria>") — no máximo 500 canais por categoria, e no máximo 3 listas no total. Para atualizar uma categoria, toque nela de novo.
4. Os canais aparecem na lista com busca e ★, igual aos outros.

O endereço, o usuário e a senha ficam só no aparelho, nunca vão para o site. Para desconectar, toque em **Desconectar** (as listas já salvas continuam lá até você remover). Sem VOD (filmes e séries) por enquanto. Alguns canais podem não abrir no iPad antigo, dependendo do formato do vídeo — nesse caso, aparecem apagados com o aviso "pode não abrir neste aparelho".

### YouTube (só em aparelhos novos)

Em aparelhos novos aparece um botão **YouTube** no menu (no iPad mini 1 ele nem aparece, porque o YouTube não funciona no iOS 9). Em iOS 10–11, a aba é simples: vídeos salvos, adicionar link e abrir no YouTube. Em iOS 12 ou mais novo (por exemplo, iPad Air 1), ela também busca no YouTube quando o serviço está configurado. Para usar: 1. Ache o vídeo no app do YouTube e copie o link, ou digite o nome dele na busca. 2. Cole o link aqui e toque em **Adicionar** — no máximo 30 vídeos; se você não digitar um nome, o app busca o nome verdadeiro do vídeo. Com o serviço atualizado e a chave do YouTube, ele confere antes se o vídeo pode tocar dentro da Central e avisa se o dono desativou a reprodução em outros sites. 3. Toque no vídeo na lista para assistir em tela cheia, com o player oficial do YouTube, ou toque em **YouTube** ao lado dele para abrir a página completa. O botão **Buscar** e a tecla Enter procuram nos vídeos que você já adicionou e, se o serviço estiver configurado com a chave do YouTube, também no YouTube — a busca mostra 25 resultados por vez, só de vídeos que podem tocar aqui, com botão **Mais resultados**. Se um vídeo não tocar aqui, a Central explica o motivo e mostra o botão **Abrir no YouTube**. Toque em **Minimizar** para voltar à tela inicial com o vídeo continuando no cantinho, igual ao mini player da TV; toque no vídeo pequeno para voltar à tela cheia, ou no ✕ para fechar. Para remover, toque em **Remover** ao lado do vídeo.

### Buscar no YouTube (opcional, com a sua própria chave)

O botão **Buscar** da aba YouTube procura nos vídeos que você já adicionou. Para ele procurar também no YouTube, mostrando os resultados com título, canal e botão **Adicionar**, é preciso uma chave gratuita do YouTube, guardada no seu próprio serviço do Google — cada pessoa usa a sua chave, e sem ela a aba continua funcionando só com os vídeos salvos. É grátis, e a busca tem um limite de **100 chamadas de busca por dia por chave** (cada página de **Mais resultados** conta como uma chamada). Faça no computador, com calma:

1. Abra **https://console.cloud.google.com** e entre com a sua conta Google (a mesma do serviço de rotas, se já tiver um).
2. No topo da página, toque no nome do projeto (ou em **Selecionar projeto**) e depois em **Novo projeto**. Dê um nome ao projeto, por exemplo **Central**, e toque em **Criar**. Espere a página carregar com o projeto novo selecionado (o nome dele aparece no topo).
3. No menu da esquerda (as três linhas), vá em **APIs e serviços → Biblioteca**. Na busca da biblioteca, digite **YouTube Data API v3**, abra o resultado e toque em **Ativar**. Espere aparecer “API ativada”.
4. Ainda em **APIs e serviços**, vá em **Credenciais** (no menu da esquerda). Toque em **+ Criar credenciais** (no topo) e escolha **Chave de API**. Vai aparecer uma janela com a sua chave (um texto longo com letras e números). Toque em **Copiar** e guarde essa chave num lugar seguro. **Não publique essa chave em nenhum lugar** — quem tiver ela gasta a sua cota de buscas.
5. **(Recomendado, para proteger a chave)** Na mesma janela ou depois, em **Credenciais**, toque no nome da chave que você criou. Em **Restrições de API**, escolha **Restringir chave** e marque só **YouTube Data API v3**. Toque em **Salvar**. Assim, mesmo que alguém veja a chave, ela só serve para buscar no YouTube.
6. Abra **https://script.google.com** e abra o projeto do serviço de rotas (o mesmo onde está o arquivo `servico-rotas.gs` — se você ainda não tem o serviço, siga primeiro o passo a passo da seção anterior e volte aqui depois).
7. Clique na **engrenagem (Configurações do projeto)** → **Propriedades do script** → **Adicionar propriedade**:
   - Propriedade: `YTKEY`
   - Valor: a chave que você copiou no passo 4 → **Salvar**
   
   A YTKEY fica ao lado da CHAVE, que continua lá. Sem a YTKEY, a busca no YouTube não funciona — o resto continua normal.
8. Publique uma versão nova do serviço para a mudança valer: **Implantar → Gerenciar implantações** → toque no **lápis** da implantação que já existe → em **Versão**, escolha **Nova versão** → **Implantar**. O endereço do serviço continua o mesmo, então não precisa mudar nada no tablet.
9. Teste na Central: abra a aba **YouTube**, digite qualquer coisa na busca e toque em **Buscar**. Abaixo dos seus vídeos salvos aparece a seção **Resultados do YouTube**, com miniatura, título e canal. Toque em **Adicionar** num resultado para guardar o vídeo na sua lista.

**Se der erro:**
- “Para buscar no YouTube, configure a chave”: falta criar a YTKEY no passo 7, ou a versão nova do passo 8 não foi publicada. Confira as duas coisas.
- “Não consegui buscar no YouTube agora”: pode ser a internet, ou a cota do dia acabou (cerca de 100 buscas por dia por chave). Tente de novo mais tarde.
- “Chave incorreta” ou “acesso negado”: é a CHAVE do serviço, não a YTKEY. Confira a CHAVE em Ajustes → Avançado, letra por letra.

**Para trocar a chave do YouTube:** crie outra chave no Google Cloud (passo 4), troque o valor da YTKEY nas Propriedades do script e publique uma nova versão (passo 8).

**Quem já tinha o serviço:** para a busca nova (25 resultados incorporáveis, **Mais resultados** e conferência ao colar link) valer, cole a versão atual de `scripts/servico-rotas.gs` no projeto do Apps Script e publique uma nova versão, como no passo 8. Sem isso, a Central continua funcionando, mas com a busca antiga e sem a conferência prévia.
- 🌗 Tema claro, escuro ou automático (pelo pôr do sol)
- 🌤 Tempo e alertas de **Pelotas/RS** (padrão do projeto)

## O que precisa de um serviço seu (gratuito)

- 🧭 **Busca de endereço e navegação curva a curva**, com voz
- 📰 **Notícias** (RSS, só texto)
- 🌤 **Tempo da sua cidade** (em vez de Pelotas)
- 🔎 **Busca de vídeos no YouTube** (opcional, com a sua própria chave — veja a seção “Buscar no YouTube”)

Tablets antigos não conseguem acessar esses serviços sozinhos, porque recusam os certificados de segurança atuais.
A solução é uma “ponte” gratuita na **sua própria conta Google** (Google Apps Script). Cada pessoa cria a sua: assim
ninguém usa a conta de ninguém. Em aparelhos novos (navegador atual), busca de endereço e rotas tentam funcionar
direto, sem o serviço — se o serviço falhar, a Central tenta direto antes de desistir. As notícias continuam
precisando do serviço em qualquer aparelho.

### Passo a passo (uns 5 minutos, de preferência no computador)

1. Abra o arquivo [`scripts/servico-rotas.gs`](scripts/servico-rotas.gs) deste repositório e copie **todo** o texto, do início ao fim.
2. Acesse **https://script.google.com** → **Novo projeto** → apague o código que vem pronto, cole o texto copiado e salve.
3. **Obrigatório:** clique na **engrenagem (Configurações do projeto)** → **Propriedades do script** → **Adicionar propriedade**:
   - Propriedade: `CHAVE`
   - Valor: uma senha curta sua (ex.: 8 letras e números) → **Salvar**
   
   Sem essa chave o serviço não responde a ninguém. Anote a chave, você vai digitá-la no tablet.
  
  Opcional: para a busca no YouTube, crie também a propriedade `YTKEY` — o passo a passo completo está na seção “Buscar no YouTube”.
4. Clique em **Implantar → Nova implantação** → engrenagem → **App da Web**:
   - Executar como: **Eu**
   - Quem pode acessar: **Qualquer pessoa**
   - **Implantar** e autorize. Se aparecer “O Google não verificou este app”: **Avançado → Acessar** (o app é seu).
5. Copie o **URL do app da Web** (começa com `https://script.google.com/macros/s/` e termina com `/exec`).
6. Na Central: **Ajustes → Avançado → Serviço de rotas, notícias e tempo** → cole o endereço e a **mesma chave do passo 3** →
   **Salvar** → **Testar**. Tem que aparecer “✓ Funcionando”.

**Se der erro:**
- “Chave incorreta” ou “acesso negado”: a chave no tablet é diferente da que está no Google. Confira letra por letra.
- “Sem resposta”: o endereço está incompleto ou a implantação não foi feita. Refaça o passo 4 e copie o URL de novo.
- “Serviço sem chave configurada”: falta criar a CHAVE no passo 3.

**Dica:** se configurou num computador, toque em **Gerar link** e abra esse link no tablet (por exemplo, enviando
para você mesmo por e-mail): ele já fica configurado, sem digitar endereços longos. O link contém a sua chave — não publique.

### É seguro?

- O script só recebe a permissão de **“conectar a serviços externos”**: não tem acesso ao seu e-mail, Drive ou fotos.
- Sem a sua **CHAVE**, ele responde “acesso negado”. Há também um limite de pedidos por minuto.
- A chave fica só nas configurações do seu projeto no Google e no seu tablet — nunca no GitHub.
- Para trocar a chave: Configurações do projeto → Propriedades do script → mude `CHAVE` e atualize no tablet.

## Dicas de uso

- Ajustes do iPad → Geral → **Bloqueio Automático → Nunca**, para a tela não apagar no carro.
- Segure o dedo num ponto do mapa para traçar rota até ele.
- O volume é pelos botões do tablet.
- YouTube não funciona no iOS 9 — por isso a aba YouTube só aparece em aparelhos novos (não aparece no iPad mini 1).

## Versões de reserva

As versões anteriores não ficam em pastas no site: elas estão no histórico do Git e nas branches `backup/...` do repositório. Se algo der errado numa atualização, a versão anterior é restaurada a partir delas.

## Créditos

Criada por **André** — Instagram [@andrececere](https://instagram.com/andrececere).

Dados e serviços: mapas © colaboradores do [OpenStreetMap](https://www.openstreetmap.org/copyright), CARTO e Esri ·
rotas Valhalla/OSRM (FOSSGIS) · busca Nominatim/Photon · rádios [Radio Browser](https://www.radio-browser.info) ·
podcasts Apple · tempo Open-Meteo e MET Norway · alertas INMET · notícias de cada veículo de origem · mapa com [Leaflet](https://leafletjs.com).

Projeto pessoal e sem fins lucrativos. Os serviços gratuitos usados têm regras próprias de uso; para uso comercial,
seria preciso contratar planos adequados.

## Licença

Licença MIT (veja o arquivo [LICENSE](LICENSE)): pode usar, copiar, modificar e distribuir, mantendo os créditos ao autor.
