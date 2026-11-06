"""
Catalogo.py — contenido para el visitante del Parque Angostura (en inglés).

Cada ave tiene: nombre en inglés, descripción, dato curioso, hábitat, dieta y
una trivia de 5 preguntas. Las claves son los mismos id_ave de PostgreSQL
(los de CLASES_AVE en Historial.py).

Si la base de datos no responde, la aplicación usa este catálogo completo
como respaldo, así que el visitante nunca ve una pantalla vacía.
"""

from Negocio.Preguntas import trivia_extra  # noqa: E402


def _p(pregunta, opciones, correcta, explicacion):
    return {"q": pregunta, "options": opciones, "answer": correcta, "why": explicacion}


AVES_INFO = {
    1: dict(
        name="Red-gartered Coot",
        local_name="Tagua común",
        scientific="Fulica armillata",
        image="Tagua.jpg",
        sound="Tagua.mp3",
        habitat="Lakes, ponds and marshes",
        diet="Water plants and small animals",
        description=(
            "Look for a dark, round-bodied bird with a bright yellow bill and a red band "
            "on its legs: the 'garter' that gives it its name. Coots are not ducks. They "
            "belong to the rail family and have special lobed toes, like built-in paddles, "
            "that help them swim and walk on soft mud. They graze on water plants and build "
            "floating nests hidden in the reeds."
        ),
        fun_fact=(
            "A coot's toes are not webbed like a duck's. Each toe has its own wide lobe, "
            "which folds back when the bird lifts its foot to walk."
        ),
        trivia=[
            _p("What gives the Red-gartered Coot its name?",
               ["Red feathers on its head", "A red band on its legs", "A red patch on its tail"], 1,
               "The red 'garter' band on its legs gives the coot its name."),
            _p("Coots are not ducks. Which family do they belong to?",
               ["Ducks and geese", "The rail family", "The heron family"], 1,
               "Coots are rails, a family of marsh birds."),
            _p("What helps a coot swim and walk on soft mud?",
               ["Lobed toes", "Webbed wings", "A paddle-shaped tail"], 0,
               "Each toe has a wide lobe, like a built-in paddle."),
            _p("What does a coot mostly eat?",
               ["Large fish", "Seeds from tall trees", "Water plants"], 2,
               "Coots graze on water plants and also eat small animals."),
            _p("Where does a coot build its nest?",
               ["Floating among the reeds", "High in a tree", "In an underground burrow"], 0,
               "Its nest floats, hidden in the reeds."),
        ],
    ),
    2: dict(
        name="Black-necked Swan",
        local_name="Cisne de cuello negro",
        scientific="Cygnus melancoryphus",
        image="CisneCuelloNegro.png",
        sound="CisneCuelloNegro.mp3",
        habitat="Lakes, lagoons and wetlands",
        diet="Water plants",
        description=(
            "The largest waterfowl in South America. Its white body, black neck and bright "
            "red knob at the base of the bill make it unmistakable. Pairs stay together and "
            "raise their young as a team, and the babies often hitch a ride on a parent's "
            "back. They feed by dipping their long necks underwater to reach water plants."
        ),
        fun_fact=(
            "Baby swans, called cygnets, can ride on a parent's back, snug between the "
            "wings, to stay warm and safe."
        ),
        trivia=[
            _p("What makes the Black-necked Swan special in South America?",
               ["It is the smallest waterfowl", "It is the largest waterfowl", "It is the fastest flyer"], 1,
               "It is the largest waterfowl in South America."),
            _p("What do you see at the base of its bill?",
               ["A bright red knob", "A yellow stripe", "A blue spot"], 0,
               "The red knob is one of its best clues."),
            _p("What are baby swans called?",
               ["Chicks", "Goslings", "Cygnets"], 2,
               "Baby swans are called cygnets."),
            _p("Where do cygnets sometimes ride?",
               ["In a tree nest", "On a parent's back", "Inside a burrow"], 1,
               "They hitch a ride on a parent's back, between the wings."),
            _p("How does it reach water plants?",
               ["It digs with its feet", "It dips its long neck underwater", "It waits for food to float by"], 1,
               "Its long neck works like a built-in fishing rod."),
        ],
    ),
    3: dict(
        name="Franklin's Gull",
        local_name="Gaviota de Franklin",
        scientific="Leucophaeus pipixcan",
        image="GaviotaFranklin.png",
        sound="GaviotaFranklin.mp3",
        habitat="Wetlands, lakes and coasts",
        diet="Insects and small fish",
        description=(
            "A small, graceful gull and a true globetrotter. It breeds in the prairies and "
            "marshes of North America, then flies thousands of kilometers south to spend the "
            "winter in South America, including Chile. In breeding season it wears a dark "
            "hood with bold white 'eyelids'. Unlike many gulls, it eats lots of insects, "
            "often catching them in the air."
        ),
        fun_fact=(
            "Franklin's Gulls make one of the longest migrations of any gull, travelling "
            "thousands of kilometers each way between North and South America."
        ),
        trivia=[
            _p("Where does Franklin's Gull breed?",
               ["Prairies and marshes of North America", "Glaciers of Patagonia", "Tropical rainforests"], 0,
               "It breeds in the prairies and marshes of North America."),
            _p("What does it do every year?",
               ["Stays in one pond all its life", "Migrates between North and South America", "Sleeps through the winter"], 1,
               "It migrates thousands of kilometers each way."),
            _p("Unlike many gulls, what does it eat a lot of?",
               ["Seashells", "Acorns", "Insects"], 2,
               "It often catches insects in the air."),
            _p("What does it wear in breeding season?",
               ["A long crest", "A dark hood with white 'eyelids'", "A bright red crown"], 1,
               "The dark hood and white 'eyelids' appear in breeding season."),
            _p("How far does it travel on its migration?",
               ["Thousands of kilometers", "Only a few hundred meters", "It never leaves the park"], 0,
               "It is one of the longest gull migrations."),
        ],
    ),
    4: dict(
        name="Great Grebe",
        local_name="Huala",
        scientific="Podiceps major",
        image="Huala.png",
        sound="Huala.mp3",
        habitat="Lakes and lagoons",
        diet="Fish and aquatic animals",
        description=(
            "The largest grebe in the world, easy to spot by its long, slender bill, grey "
            "head and rusty-red neck. It is an expert diver that chases fish underwater, "
            "and its feet sit far back on its body: great for swimming, clumsy on land. "
            "Grebes perform elaborate courtship dances and carry their chicks on their backs."
        ),
        fun_fact=(
            "Grebes swallow their own feathers! Scientists think the feathers line the "
            "stomach and protect it from sharp fish bones."
        ),
        trivia=[
            _p("What makes the Great Grebe special?",
               ["It is the smallest grebe", "It is the largest grebe in the world", "It cannot swim"], 1,
               "It is the largest grebe in the world."),
            _p("What color is its neck?",
               ["Rusty red", "Bright blue", "Pure white"], 0,
               "Its neck is rusty red, with a grey head."),
            _p("How does it catch fish?",
               ["Swooping from the sky", "Digging in the mud", "Diving underwater"], 2,
               "It is an expert diver."),
            _p("How do grebes carry their chicks?",
               ["In their beaks", "On their backs", "In their feet"], 1,
               "Chicks ride on a parent's back."),
            _p("What odd thing do grebes do with feathers?",
               ["Swallow them", "Bury them in sand", "Give them to other birds"], 0,
               "They swallow feathers, probably to protect their stomachs."),
        ],
    ),
    5: dict(
        name="Red Shoveler",
        local_name="Pato cuchara",
        scientific="Spatula platalea",
        image="PatoCuchara.png",
        sound="PatoCuchara.mp3",
        habitat="Shallow lagoons and marshes",
        diet="Seeds, insects and tiny creatures",
        description=(
            "Spot it by the enormous spoon-shaped bill. Tiny comb-like plates along its "
            "edges work like a sieve: the duck sweeps its bill from side to side through "
            "shallow water and strains out seeds, insects and other small food. The male's "
            "warm cinnamon body makes it easy to find among the reeds."
        ),
        fun_fact=(
            "A shoveler filters its food with comb-like edges on its bill, a bit like a "
            "whale filtering food with baleen."
        ),
        trivia=[
            _p("What is the Red Shoveler's best-known feature?",
               ["Bright red legs", "A tall feathered crest", "A huge spoon-shaped bill"], 2,
               "Its spoon-shaped bill gives it its name."),
            _p("How does it feed?",
               ["It strains tiny food from the water", "It spears fish from above", "It digs for worms in forests"], 0,
               "It strains seeds and small animals out of the water."),
            _p("What are the comb-like edges of its bill for?",
               ["Singing", "Filtering food", "Fighting rivals"], 1,
               "They work like a sieve."),
            _p("How does it move its bill while feeding?",
               ["Straight up and down", "It keeps it still", "Side to side"], 2,
               "It sweeps its bill from side to side."),
            _p("Where does it feed?",
               ["In shallow water", "At the top of trees", "In the deep ocean"], 0,
               "It feeds in shallow water."),
        ],
    ),
    6: dict(
        name="Yellow-billed Pintail",
        local_name="Pato jergón",
        scientific="Anas georgica",
        image="PatoJergon.png",
        sound="PatoJergon.mp3",
        habitat="Lakes, lagoons and marshes",
        diet="Plants and seeds",
        description=(
            "A slender, elegant duck with a yellow bill striped in black. Its long, pointed "
            "tail gives the pintail its name. It lives on lakes and lagoons and feeds mostly "
            "on plants and seeds. When food is below the surface it 'tips up', head down and "
            "tail pointing at the sky, to reach it."
        ),
        fun_fact=(
            "When a pintail tips up to feed, you can only see its tail above the water, "
            "like a little periscope in reverse."
        ),
        trivia=[
            _p("What does the name 'pintail' refer to?",
               ["Its pink feet", "Its pointed tail", "Its pin-shaped bill"], 1,
               "It has a long, pointed tail."),
            _p("What color is its bill?",
               ["Yellow with a black stripe", "All red", "Bright blue"], 0,
               "The bill is yellow with a black stripe."),
            _p("How does it feed in shallow water?",
               ["It dives deep", "It hunts from the sky", "It tips up, tail in the air"], 2,
               "It tips up, head down and tail in the air."),
            _p("What does it mostly eat?",
               ["Only large fish", "Plants and seeds", "Fruit from trees"], 1,
               "It feeds mostly on plants and seeds."),
            _p("Where can you see it?",
               ["Lakes and lagoons", "Dry deserts", "Snowy peaks"], 0,
               "It lives on lakes and lagoons."),
        ],
    ),
    7: dict(
        name="Lake Duck",
        local_name="Pato rana de pico delgado",
        scientific="Oxyura vittata",
        image="PatoRana.png",
        sound="PatoRana.mp3",
        habitat="Lakes and reedy wetlands",
        diet="Seeds and aquatic invertebrates",
        description=(
            "A small, chubby diving duck with a long, stiff tail that it often holds up or "
            "lets trail in the water. It swims low, with its body almost submerged, and "
            "seldom takes to the air: when danger appears, it dives instead. In breeding "
            "season the male's bill turns bright blue."
        ),
        fun_fact=(
            "In breeding season the male Lake Duck's bill turns bright blue, a built-in "
            "'look at me!' sign."
        ),
        trivia=[
            _p("What is special about its tail?",
               ["It has no tail", "It is bright red", "It is long and stiff"], 2,
               "Its long, stiff tail is often held up."),
            _p("How does it escape danger?",
               ["It dives underwater", "It flies far away", "It hides in trees"], 0,
               "It prefers to dive instead of flying."),
            _p("What color does the male's bill turn in breeding season?",
               ["Pink", "Bright blue", "Green"], 1,
               "The bill turns bright blue."),
            _p("How does it swim?",
               ["Upside down", "Low in the water", "Standing on one leg"], 1,
               "It swims with its body almost submerged."),
            _p("How often does it take to the air?",
               ["Seldom, it prefers to dive", "Every day over mountains", "Only at night"], 0,
               "It seldom flies."),
        ],
    ),
    8: dict(
        name="Neotropic Cormorant",
        local_name="Yeco",
        scientific="Nannopterum brasilianum",
        image="Yeco.png",
        sound="Yeco.mp3",
        habitat="Rivers, lakes and coasts",
        diet="Fish",
        description=(
            "A sleek, dark water bird with a hooked bill and a patch of yellow skin at the "
            "throat. It is a superb fish-hunter that dives and swims underwater, pushing "
            "itself with its feet. Its feathers soak up water, so after fishing you will "
            "often see it perched with wings spread wide, drying in the sun. It nests in "
            "groups called colonies."
        ),
        fun_fact=(
            "Cormorant feathers soak up water. That helps them dive, but they must stand "
            "in the sun with wings open to dry afterwards."
        ),
        trivia=[
            _p("Why does it spread its wings after fishing?",
               ["To scare away fish", "To say hello", "To dry its feathers"], 2,
               "Its feathers soak up water, so it dries them in the sun."),
            _p("How does it hunt?",
               ["Diving for fish", "Digging for worms", "Catching flies in the air"], 0,
               "It dives and chases fish underwater."),
            _p("What is at its throat?",
               ["A long red beard", "A patch of yellow skin", "Bright blue feathers"], 1,
               "A patch of yellow skin at the throat."),
            _p("What does it use to push itself underwater?",
               ["Its tail", "Its beak", "Its feet"], 2,
               "It pushes itself along with its feet."),
            _p("How does it nest?",
               ["In groups called colonies", "Alone on mountain tops", "Inside caves"], 0,
               "Cormorants nest in colonies."),
        ],
    ),
}


def _t(pregunta, opciones, explicacion):
    return (pregunta, opciones, explicacion)


# Versión en español. Las respuestas correctas son las mismas que en inglés
# (mismo orden de opciones), solo cambia el texto.
AVES_ES = {
    1: dict(
        name="Tagua común", habitat="Lagos, lagunas y humedales", diet="Plantas acuáticas y animales pequeños",
        description=("Busca un ave oscura y redondeada, con el pico amarillo brillante y una banda roja en las patas: "
                     "la 'liga' que le da nombre. Las taguas no son patos: pertenecen a la familia de los rálidos y "
                     "tienen dedos lobulados, como remos incorporados, que les sirven para nadar y caminar sobre el barro. "
                     "Se alimentan de plantas acuáticas y hacen nidos flotantes escondidos entre los juncos."),
        fun_fact=("Los dedos de la tagua no son palmeados como los de un pato. Cada dedo tiene su propio lóbulo, "
                  "que se pliega hacia atrás cuando levanta la pata para caminar."),
        trivia=[
            _t("¿Qué le da su nombre a la Tagua común?", ["Plumas rojas en la cabeza", "Una banda roja en las patas", "Una mancha roja en la cola"], "La banda roja, o 'liga', en sus patas le da el nombre."),
            _t("Las taguas no son patos. ¿A qué familia pertenecen?", ["Patos y gansos", "Los rálidos", "Las garzas"], "Las taguas son rálidos, una familia de aves de humedal."),
            _t("¿Qué le ayuda a nadar y a caminar sobre el barro?", ["Dedos lobulados", "Alas palmeadas", "Una cola en forma de remo"], "Cada dedo tiene un lóbulo ancho, como un remo."),
            _t("¿Qué come principalmente una tagua?", ["Peces grandes", "Semillas de árboles altos", "Plantas acuáticas"], "Pastorea plantas acuáticas y también come animales pequeños."),
            _t("¿Dónde construye su nido?", ["Flotando entre los juncos", "En lo alto de un árbol", "En una madriguera subterránea"], "Su nido flota, escondido entre los juncos."),
        ]),
    2: dict(
        name="Cisne de cuello negro", habitat="Lagos, lagunas y humedales", diet="Plantas acuáticas",
        description=("La mayor ave acuática de Sudamérica. Su cuerpo blanco, su cuello negro y la carúncula roja en la base "
                     "del pico lo hacen inconfundible. Las parejas se mantienen juntas y crían a sus polluelos en equipo; "
                     "las crías suelen viajar sobre el lomo de sus padres. Se alimentan sumergiendo el largo cuello para "
                     "alcanzar las plantas acuáticas."),
        fun_fact=("Las crías del cisne, llamadas cisnecillos, pueden viajar sobre el lomo de sus padres, entre las alas, "
                  "para mantenerse abrigadas y seguras."),
        trivia=[
            _t("¿Qué tiene de especial el Cisne de cuello negro en Sudamérica?", ["Es el ave acuática más pequeña", "Es la mayor ave acuática", "Es el volador más rápido"], "Es la mayor ave acuática de Sudamérica."),
            _t("¿Qué se ve en la base de su pico?", ["Una carúncula roja brillante", "Una raya amarilla", "Una mancha azul"], "La carúncula roja es una de sus mejores pistas."),
            _t("¿Cómo se llaman las crías del cisne?", ["Pollitos", "Ansarones", "Cisnecillos"], "Las crías del cisne se llaman cisnecillos."),
            _t("¿Dónde viajan a veces los cisnecillos?", ["En un nido en un árbol", "Sobre el lomo de sus padres", "Dentro de una madriguera"], "Viajan sobre el lomo de sus padres, entre las alas."),
            _t("¿Cómo alcanza las plantas acuáticas?", ["Cava con las patas", "Sumerge su largo cuello", "Espera a que la comida flote"], "Su largo cuello funciona como una caña de pescar."),
        ]),
    3: dict(
        name="Gaviota de Franklin", habitat="Humedales, lagos y costas", diet="Insectos y peces pequeños",
        description=("Una gaviota pequeña y elegante, y una gran viajera. Cría en las praderas y pantanos de Norteamérica y "
                     "luego vuela miles de kilómetros al sur para pasar el invierno en Sudamérica, incluido Chile. En época "
                     "de cría luce una capucha oscura con 'párpados' blancos. A diferencia de muchas gaviotas, come muchos "
                     "insectos, que a menudo atrapa en el aire."),
        fun_fact=("La Gaviota de Franklin realiza una de las migraciones más largas entre las gaviotas, con miles de "
                  "kilómetros en cada sentido entre Norteamérica y Sudamérica."),
        trivia=[
            _t("¿Dónde cría la Gaviota de Franklin?", ["En praderas y pantanos de Norteamérica", "En glaciares de la Patagonia", "En selvas tropicales"], "Cría en las praderas y pantanos de Norteamérica."),
            _t("¿Qué hace cada año?", ["Se queda en una laguna toda su vida", "Migra entre Norteamérica y Sudamérica", "Duerme durante el invierno"], "Migra miles de kilómetros en cada sentido."),
            _t("A diferencia de muchas gaviotas, ¿qué come en gran cantidad?", ["Conchas", "Bellotas", "Insectos"], "A menudo atrapa insectos en el aire."),
            _t("¿Qué luce en época de cría?", ["Un largo copete", "Una capucha oscura con 'párpados' blancos", "Una corona roja brillante"], "La capucha oscura y los 'párpados' blancos aparecen en época de cría."),
            _t("¿Cuánto viaja en su migración?", ["Miles de kilómetros", "Solo unos cientos de metros", "Nunca sale del parque"], "Es una de las migraciones más largas entre las gaviotas."),
        ]),
    4: dict(
        name="Huala", habitat="Lagos y lagunas", diet="Peces y animales acuáticos",
        description=("El zampullín más grande del mundo, fácil de reconocer por su pico largo y delgado, su cabeza gris y "
                     "su cuello rojizo. Es una experta buceadora que persigue peces bajo el agua, y sus patas están muy "
                     "atrás en el cuerpo: excelentes para nadar, torpes en tierra. Realiza elaboradas danzas de cortejo y "
                     "lleva a sus polluelos sobre el lomo."),
        fun_fact=("¡Los zampullines se tragan sus propias plumas! Los científicos creen que las plumas recubren el "
                  "estómago y lo protegen de las espinas de los peces."),
        trivia=[
            _t("¿Qué tiene de especial la Huala?", ["Es el zampullín más pequeño", "Es el zampullín más grande del mundo", "No sabe nadar"], "Es el zampullín más grande del mundo."),
            _t("¿De qué color es su cuello?", ["Rojizo", "Azul brillante", "Blanco puro"], "Su cuello es rojizo, con la cabeza gris."),
            _t("¿Cómo atrapa peces?", ["Se lanza desde el cielo", "Cavando en el barro", "Buceando bajo el agua"], "Es una experta buceadora."),
            _t("¿Cómo llevan los zampullines a sus polluelos?", ["En el pico", "Sobre el lomo", "En las patas"], "Los polluelos viajan sobre el lomo de sus padres."),
            _t("¿Qué cosa curiosa hacen con las plumas?", ["Se las tragan", "Las entierran en la arena", "Se las regalan a otras aves"], "Se tragan plumas, probablemente para proteger su estómago."),
        ]),
    5: dict(
        name="Pato cuchara", habitat="Lagunas poco profundas y pantanos", diet="Semillas, insectos y criaturas diminutas",
        description=("Se reconoce por su enorme pico en forma de cuchara. Unas laminillas como peines en los bordes funcionan "
                     "como un colador: el pato mueve el pico de lado a lado por el agua poco profunda y filtra semillas, "
                     "insectos y otros alimentos pequeños. El cálido color canela del macho lo hace fácil de encontrar "
                     "entre los juncos."),
        fun_fact=("El pato cuchara filtra su comida con los bordes en forma de peine de su pico, un poco como una ballena "
                  "que filtra alimento con sus barbas."),
        trivia=[
            _t("¿Cuál es la característica más conocida del Pato cuchara?", ["Patas rojas brillantes", "Un alto copete de plumas", "Un enorme pico en forma de cuchara"], "Su pico en forma de cuchara le da el nombre."),
            _t("¿Cómo se alimenta?", ["Filtra comida diminuta del agua", "Ensarta peces desde arriba", "Cava lombrices en los bosques"], "Filtra semillas y animales pequeños del agua."),
            _t("¿Para qué sirven los bordes en forma de peine de su pico?", ["Para cantar", "Para filtrar comida", "Para pelear con rivales"], "Funcionan como un colador."),
            _t("¿Cómo mueve el pico mientras se alimenta?", ["Recto, arriba y abajo", "Lo mantiene quieto", "De lado a lado"], "Mueve el pico de lado a lado."),
            _t("¿Dónde se alimenta?", ["En aguas poco profundas", "En la copa de los árboles", "En el océano profundo"], "Se alimenta en aguas poco profundas."),
        ]),
    6: dict(
        name="Pato jergón", habitat="Lagos, lagunas y pantanos", diet="Plantas y semillas",
        description=("Un pato esbelto y elegante, con el pico amarillo rayado de negro. Su cola larga y puntiaguda le da "
                     "el nombre en inglés ('pintail'). Vive en lagos y lagunas y se alimenta sobre todo de plantas y "
                     "semillas. Cuando la comida está bajo la superficie, 'se pone de cola': cabeza abajo y cola hacia el "
                     "cielo, para alcanzarla."),
        fun_fact=("Cuando un pato jergón se pone de cola para comer, solo se ve su cola sobre el agua, "
                  "como un pequeño periscopio al revés."),
        trivia=[
            _t("¿A qué se refiere el nombre en inglés 'pintail'?", ["A sus patas rosadas", "A su cola puntiaguda", "A su pico en forma de alfiler"], "Tiene una cola larga y puntiaguda."),
            _t("¿De qué color es su pico?", ["Amarillo con una raya negra", "Todo rojo", "Azul brillante"], "El pico es amarillo con una raya negra."),
            _t("¿Cómo se alimenta en aguas poco profundas?", ["Bucea profundo", "Caza desde el cielo", "Se pone de cola, con la cola al aire"], "Se pone de cola: cabeza abajo y cola al aire."),
            _t("¿Qué come principalmente?", ["Solo peces grandes", "Plantas y semillas", "Fruta de los árboles"], "Se alimenta sobre todo de plantas y semillas."),
            _t("¿Dónde se puede ver?", ["Lagos y lagunas", "Desiertos secos", "Cumbres nevadas"], "Vive en lagos y lagunas."),
        ]),
    7: dict(
        name="Pato rana de pico delgado", habitat="Lagos y humedales con juncos", diet="Semillas e invertebrados acuáticos",
        description=("Un pato buceador pequeño y regordete, con una cola larga y rígida que a menudo mantiene erguida o deja "
                     "arrastrar en el agua. Nada muy bajo, con el cuerpo casi sumergido, y rara vez vuela: cuando aparece "
                     "un peligro, se sumerge. En época de cría, el pico del macho se vuelve azul brillante."),
        fun_fact=("En época de cría, el pico del macho del Pato rana se vuelve azul brillante, "
                  "un letrero incorporado que dice '¡mírame!'."),
        trivia=[
            _t("¿Qué tiene de especial su cola?", ["No tiene cola", "Es de color rojo brillante", "Es larga y rígida"], "Su cola larga y rígida suele mantenerse erguida."),
            _t("¿Cómo escapa del peligro?", ["Se sumerge bajo el agua", "Vuela muy lejos", "Se esconde en los árboles"], "Prefiere sumergirse en lugar de volar."),
            _t("¿De qué color se vuelve el pico del macho en época de cría?", ["Rosado", "Azul brillante", "Verde"], "El pico se vuelve azul brillante."),
            _t("¿Cómo nada?", ["Boca abajo", "Bajo en el agua", "Parado en una pata"], "Nada con el cuerpo casi sumergido."),
            _t("¿Con qué frecuencia vuela?", ["Rara vez, prefiere sumergirse", "Todos los días sobre las montañas", "Solo de noche"], "Rara vez vuela."),
        ]),
    8: dict(
        name="Yeco", habitat="Ríos, lagos y costas", diet="Peces",
        description=("Un ave acuática oscura y estilizada, con el pico ganchudo y una mancha de piel amarilla en la garganta. "
                     "Es un excelente cazador de peces que bucea y nada bajo el agua, impulsándose con las patas. Sus plumas "
                     "se empapan, así que después de pescar suele verse posado con las alas muy abiertas, secándose al sol. "
                     "Anida en grupos llamados colonias."),
        fun_fact=("Las plumas del yeco se empapan de agua. Eso le ayuda a bucear, pero después debe pararse al sol "
                  "con las alas abiertas para secarse."),
        trivia=[
            _t("¿Por qué abre las alas después de pescar?", ["Para asustar a los peces", "Para saludar", "Para secar sus plumas"], "Sus plumas se empapan, así que las seca al sol."),
            _t("¿Cómo caza?", ["Buceando tras los peces", "Cavando en busca de lombrices", "Atrapando moscas en el aire"], "Bucea y persigue peces bajo el agua."),
            _t("¿Qué tiene en la garganta?", ["Una larga barba roja", "Una mancha de piel amarilla", "Plumas azules brillantes"], "Una mancha de piel amarilla en la garganta."),
            _t("¿Con qué se impulsa bajo el agua?", ["Con la cola", "Con el pico", "Con las patas"], "Se impulsa con las patas."),
            _t("¿Cómo anida?", ["En grupos llamados colonias", "Solo, en la cima de montañas", "Dentro de cuevas"], "Los yecos anidan en colonias."),
        ]),
}
_RESPUESTAS = {1: [1, 1, 0, 2, 0], 2: [1, 0, 2, 1, 1], 3: [0, 1, 2, 1, 0], 4: [1, 0, 2, 1, 0],
               5: [2, 0, 1, 2, 0], 6: [1, 0, 2, 1, 0], 7: [2, 0, 1, 1, 0], 8: [2, 0, 1, 2, 0]}


def _en_espanol(id_ave):
    base, es = AVES_INFO.get(id_ave), AVES_ES.get(id_ave)
    if not base or not es:
        return base
    datos = dict(base)
    datos.update(name=es["name"], habitat=es["habitat"], diet=es["diet"],
                 description=es["description"], fun_fact=es["fun_fact"])
    datos["trivia"] = [_p(q, o, _RESPUESTAS[id_ave][k], w) for k, (q, o, w) in enumerate(es["trivia"])]
    return datos


def info(id_ave, lang="en"):
    """Contenido del ave en el idioma pedido ('en' o 'es'), o None si no existe.
    La trivia incluye la piscina completa de preguntas (5 base + extras)."""
    datos = _en_espanol(id_ave) if lang == "es" else AVES_INFO.get(id_ave)
    if datos is None:
        return None
    datos = dict(datos)
    datos["trivia"] = list(datos["trivia"]) + trivia_extra(id_ave, lang)
    return datos
