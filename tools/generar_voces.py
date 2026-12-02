# Genera las voces del modo historia con ElevenLabs (una sola vez).
# Modelo eleven_v3: actua las lineas con etiquetas como [susurrando] o [con miedo].
# Guarda cada linea en public/audio/voz/<clave>.mp3 y le iguala el volumen con ffmpeg.
# Si el archivo ya existe, no lo vuelve a pedir.
# La clave de la API se toma del helper local eleven_check (no se guarda en este repo).
#
# Uso:  py -3 tools/generar_voces.py                    (desde la raiz del proyecto)
#       py -3 tools/generar_voces.py --rehacer pr_caja  (vuelve a generar esas lineas)
#       py -3 tools/generar_voces.py --todo             (vuelve a generar todas)
import json, os, subprocess, sys, urllib.parse, urllib.request

try:
    sys.path.insert(0, r"C:\Users\nohoscar\Desktop\La Milpa\programa")
    from eleven_check import clave  # noqa: E402
except Exception:
    def clave():   # sin el helper: usa la variable de entorno (la clave nunca se guarda en el repo)
        k = os.environ.get("ELEVENLABS_API_KEY")
        if not k:
            sys.exit("Falta la variable de entorno ELEVENLABS_API_KEY")
        return k

OUT = os.path.join(os.path.dirname(__file__), "..", "public", "audio", "voz")
API = "https://api.elevenlabs.io/v1"

# Voces en espanol mexicano / latino (biblioteca de ElevenLabs)
ALEX = ("vPrtQbTwtAoP87VnQmID", "Mateo Aragon")
TOMMY = ("ihKwLOjVUMG4lgUI6meZ", "Leo")
PAPA = ("ojGau167OE7nUATM1xDa", "Marto")
MILLER = ("iDEmt5MnqUotdwCIVplo", "Enrique Mondragon")
RUIZ = ("YoejkEMZaHndf2ayP6nE", "Navarro Voice")
CONSEJERA = ("hHjbwzYZW17oh0p05AKv", "Gabriela")

LINEAS = {
    "op_1": (ALEX, "[cansado, en voz baja] Papá tenía turno doble esa noche. Me tocaba cuidar a Tommy. [suspira] Como siempre."),
    "op_2": (ALEX, "[inquieto] Al pasar junto al bosque... sentí que algo me miraba. [pausa] Algo alto. [susurrando] Quieto."),
    "op_3": (ALEX, "Cuando llegué, la casa estaba a oscuras. [pausa] [con miedo] Y la ventana del cuarto de Tommy... abierta de par en par."),
    "pr_tommy": (ALEX, "[susurrando] ¿Tommy?... [pausa] ¿Ya estás dormido?"),
    "pr_contestadora": (PAPA, "[cansado] Alex, soy papá. Me toca doble turno, llego en la mañana. Cuida a tu hermano. [pausa] [más serio, en voz baja] Y cierra la ventana de su cuarto, ¿sí? Aunque haga calor. [suplicando] Por favor."),
    "pr_dibujo": (ALEX, "[en voz baja, extrañado] Es un dibujo de Tommy. Él, en el bosque... de la mano de un señor muy alto. [pausa] El señor no tiene cara. [con miedo] Y abajo escribió: mi amigo dice que el tío Daniel me espera."),
    "pr_ventana": (ALEX, "[respirando agitado, con miedo] Había alguien allá afuera... junto a los pinos."),
    "pr_caja": (ALEX, "[en voz baja] La caja de papá. La que nunca abre. [pausa] Un recorte de mil novecientos setenta y uno. Niño de nueve años desaparece en el bosque de Willow Creek. Su hermano mayor fue el único testigo. [pausa larga] [voz quebrada] Se llamaba Daniel. Tenía nuestro apellido."),
    "pr_linterna": (ALEX, "[aliviado, en voz baja] La linterna de papá."),
    "pr_salir": (ALEX, "[decidido, con miedo] Las huellas van hacia el bosque. [traga saliva] Tengo que ir por él."),
    "in_1": (ALEX, "[en voz baja] Seguí sus huellas hasta donde empiezan los pinos. No le avisé a nadie. [risa amarga] ¿Quién me iba a creer?"),
    "n1_inicio": (ALEX, "[susurrando] Las huellas siguen el sendero. Las de Tommy... [pausa] y otras."),
    "n1_arbusto": (ALEX, "[susurrando, conteniendo la respiración] Aquí no me ve. [pausa] Creo."),
    "n1_ahi": (ALEX, "[aterrado, en un susurro] Ahí está."),
    "n1_huellas": (ALEX, "[en voz baja, con miedo] Pasos de tres metros. Ningún hombre camina así. [pausa] Y cada tanto... dejan de tocar el suelo."),
    "n1_miller": (MILLER, "[cansado, voz grave] Día catorce de búsqueda. Nunca hay cuerpos. [pausa] Nunca. [en voz baja] Los perros no ladran... se sientan... y miran hacia arriba."),
    "n1_baliza": (ALEX, "[susurrando] La baliza del sendero está apagada. Si la enciendo, veré el camino. [pausa] Pero él también me verá a mí. [decidido] Aguanta, Tommy."),
    "n1_tommy": (TOMMY, "[susurro infantil, asustado] Alex... no vengas. [pausa] [voz quebrada] Él dice que tú también eres de la familia."),
    "n1_baliza_on": (ALEX, "[jadeando, aterrado] Ya sé dónde está la salida. [pausa] Y él ya sabe dónde estoy."),
    "n2_inicio": (ALEX, "[en voz baja, inquieto] El campamento Willow. Cerrado hace años. [pausa] Y la fogata... sigue encendida."),
    "n2_bitacora": (CONSEJERA, "[cansada, nerviosa] Noche seis. Los niños dibujan al hombre flaco de los pinos. Les dije que no existe. [pausa] Hoy conté las literas. Falta una. [en voz baja] Y nadie recuerda de quién era."),
    "n2_cab1": (ALEX, "[susurrando] Tres literas."),
    "n2_cab2": (ALEX, "[susurrando] Seis."),
    "n2_cab3": (ALEX, "[susurrando, nervioso] Nueve."),
    "n2_literas": (ALEX, "[con miedo, en voz baja] Once. Solo once camas... [pausa] y en la lista hay doce nombres."),
    "n2_cinta": (CONSEJERA, "[cantando bajito, como a niños] Canten más fuerte, niños... más fuerte. [pausa] [susurrando, con miedo] Si lo ven... no lo miren a la cara."),
    "n2_tommy": (TOMMY, "[susurro infantil] Alex... por aquí. [pausa] Ven."),
    "n2_nolo": (ALEX, "[aterrado, en voz baja] Esa no es la voz de Tommy."),
    "n2_dibujo": (ALEX, "[en voz baja] Niños en círculo. En medio, la figura sin cara. [pausa] Los años: cincuenta y tres, setenta y uno, ochenta y cinco... [voz quebrada] noventa y ocho. Abajo dice: él nos cuida ahora."),
    "n2_final": (ALEX, "[agotado, en voz baja] La fogata se apagó sola. En el humo, por un segundo, vi a doce niños. [pausa larga] [voz quebrada] Uno traía la gorra de Tommy."),
    "c2_1": (ALEX, "[en voz baja] El sendero termina en un campamento de verano. Un arco podrido: Campamento Willow. [pausa] Cerrado hace décadas. [susurrando] Pero alguien dejó encendida la fogata."),
    "c3_1": (ALEX, "[con cautela, en voz baja] Entre los pinos apareció la vieja estación de guardabosques. Las ventanas rotas. La antena. [pausa] [susurrando] La radio llevaba años muda... [pausa] pero había una luz roja parpadeando."),
    "c3_2": (MILLER, "[voz lejana, entrecortada, con miedo] Base... responda. [pausa] Base... [susurrando] no es un animal. Está en la habitación."),
    "c4_1": (ALEX, "[asombrado, en voz baja] Un claro, con círculos de piedra. [pausa] En cada piedra, un nombre de niño y un año. [pausa larga] [voz quebrada] Y en la última... el nombre de Tommy. [pausa] Recién tallado."),
    "c5_1": (ALEX, "[jadeando, corriendo] Tres sombras me siguen. [pausa] O es una... repetida. [decidido] Ya no importa. Solo importa la puerta."),
    "c5_2": (TOMMY, "[susurro infantil, urgente] No mires atrás, hermano. [pausa] Corre."),
    "e_1": (TOMMY, "[infantil, llorando bajito] Alex... la puerta ya se abre. [pausa] Cruza. Yo te la sostengo."),
    "e_2": (ALEX, "[voz quebrada, muy tranquilo] Se abre una sola vez. [pausa] Y solo para uno."),
    "e_3": (ALEX, "[sonriendo, llorando] Tú vas a casa, Tommy. [pausa] Dile a papá que no tuve miedo."),
    "e_4": (TOMMY, "[gritando, llorando] ¡Alex! ¡No! [desesperado] ¡Alex!"),
    "e_5": (ALEX, "[en voz baja, cansado, en paz] Esa mañana, Tommy salió del bosque. [pausa] El bosque guardó silencio. [pausa larga] [voz quebrada] Y yo... aprendí a no tener miedo."),
    "e_6": (TOMMY, "[infantil, alegre] Papá, mira. Dibujé al señor que me cuida."),
    "e_7": (PAPA, "[voz quebrada, en un susurro] Es un niño... alto. [pausa] Con sudadera verde. [pausa larga] [llorando, sonriendo] Gracias, Alex."),
    # Susurros del bosque (se copian a public/audio/whisper_N.mp3). Voces mexicanas.
    "w_1": (CONSEJERA, "[susurrando, siniestra, muy cerca del oído] No deberías estar aquí... [pausa] da la vuelta... [pausa] el bosque ya sabe tu nombre..."),
    "w_2": (PAPA, "[susurro grave, lento, inquietante] Otro más... [pausa] otro niño que no volverá... [pausa] quédate... quédate con nosotros..."),
    "w_3": (CONSEJERA, "[susurrando, aterrada, conteniendo el aliento] Lo escuchas... está cerca... [pausa] no te muevas... no respires... [pausa] no mires..."),
    # Final bueno (la caja de musica)
    "g_1": (TOMMY, "[infantil, asombrado, en voz baja] Esa canción... [pausa] mamá la tarareaba."),
    "g_2": (ALEX, "[con ternura, voz temblorosa] La puerta se abre una sola vez... [pausa] pero nadie dijo que fuera solo para uno."),
    "g_3": (ALEX, "[en voz baja, sonriendo, con lágrimas] Cruzamos juntos. [pausa] Y el bosque, por primera vez, nos dejó ir."),
    "g_4": (PAPA, "[voz quebrada, llorando, aliviado] ¡Alex! ¡Tommy! [pausa larga] Mis niños... mis niños."),
    "g_5": (ALEX, "[en voz baja, en paz] Dejé la caja de música junto a la puerta. [pausa] A veces, de noche, todavía se oye."),
    # La Llorona y Jeff the Killer
    "ll_1": (CONSEJERA, "[llanto desgarrador, lejano, eco] ¡Aaay, mis hijos! [pausa] ¿Dónde están mis hijos?"),
    "ll_2": (CONSEJERA, "[lamento largo y quebrado] ¡Aaaay, mis hijooos!"),
    "ll_3": (CONSEJERA, "[grito aterrador, desgarrado] ¡AAAAAAAY!"),
    "j_1": (TOMMY, "[susurro siniestro, sonriendo] Duérmete... [pausa] [risita baja] jeje... duérmete, Alex."),
    "j_2": (TOMMY, "[risa histérica, enloquecida] ¡Jajajajaja! [pausa] ¡Jajajaja!"),
    "j_3": (TOMMY, "[grito furioso, enloquecido] ¡Duérmeteeee!"),
    "b_llorona": (ALEX, "[susurrando, aterrado] Ese llanto... [pausa] no la mires. Quédate quieto."),
    "b_jeff": (ALEX, "[asustado, jadeando] ¿Quién es ese...? [pausa] ¡Está sonriendo!"),
    "b_jeffgone": (ALEX, "[jadeando, temblando] Se fue... [pausa] riéndose."),
    # Alex habla solo durante el juego (frases cortas)
    "b_bat1": (ALEX, "[en voz baja, preocupado] Se me está acabando la pila... [pausa] hay que cuidarla."),
    "b_bat2": (ALEX, "[nervioso, susurrando] La luz está muy débil. No voy a ver nada."),
    "b_bat0": (ALEX, "[asustado, susurrando] Se apagó... [pausa] Tommy, aguanta."),
    "b_batnew": (ALEX, "[aliviado, en voz baja] Una pila. Gracias a quien la dejó."),
    "b_tired1": (ALEX, "[jadeando] No puedo más... [pausa] necesito respirar."),
    "b_tired2": (ALEX, "[jadeando, agotado] Las piernas me tiemblan..."),
    "b_hide": (ALEX, "[susurrando, conteniendo el aliento] Shhh... ni respirar."),
    "b_near": (ALEX, "[susurrando, con miedo] Está cerca. [pausa] Lo siento en la nuca."),
    "b_fear": (ALEX, "[temblando, susurrando] Calma, Alex... [pausa] no es real. No es real."),
    "b_chase": (ALEX, "[gritando, jadeando] ¡Corre! ¡Corre!"),
    "b_safe": (ALEX, "[jadeando, aliviado] Creo que lo perdí... [pausa] por ahora."),
    "b_idle": (ALEX, "[en voz baja, decidido] Tengo que seguir. Tommy me necesita."),
    "b_wolf": (ALEX, "[en voz baja] Lobos... [pausa] lo que faltaba."),
    "b_thunder": (ALEX, "[sobresaltado] ¡Ese trueno! [pausa] Casi me da un infarto."),
    "b_fire": (ALEX, "[asombrado, susurrando] Todo está ardiendo... [pausa] y no hay humo."),
    "b_rain": (ALEX, "[en voz baja] Llueve a cántaros. Perfecto."),
    # Acto 1: el guardabosques Ruiz y la gorra de Daniel
    "a1_ruiz_1": (RUIZ, "[firme, alzando la voz] ¡Oye, oye! El parque cerró hace una hora. Aquí no puedes pasar."),
    "a1_alex_1": (ALEX, "[agitado, desesperado] Mi hermano entró. Tiene nueve años. Vi sus huellas."),
    "a1_ruiz_2": (RUIZ, "[pausa, desvía la mirada, nervioso] ...Ahí no hay nada, muchacho. [en voz baja] Vete a tu casa. Es lo que hacen todos."),
    "a1_alex_2": (ALEX, "[molesto] ¿Todos? ¿Cuáles todos?"),
    "a1_ruiz_3": (RUIZ, "[suspira, en voz baja] Toma. Es una radio vieja. Si ves algo alto entre los pinos, no lo mires. [pausa] Y no uses el camino ancho. [apenas audible] Yo ya perdí a uno en ese bosque. Ándale, vete. Yo no te vi."),
    "a1_alex_3": (ALEX, "[en voz baja, desconfiado] Sabe más de lo que dice."),
    "a1_gorra": (ALEX, "[voz quebrada, en un susurro] Una gorra, colgada a dos metros. Adentro, bordado a mano: Daniel. [pausa] Es la gorra del recorte de mil novecientos setenta y uno. [con rabia contenida] Papá estuvo aquí. Y nunca me lo dijo."),
    # Acto 2: los doce ninos (giro del campamento)
    "k_1": (TOMMY, "[susurro infantil, con ternura] No tengas miedo. Él no nos hace daño. [pausa] Él es el que cuida."),
    "k_2": (TOMMY, "[susurro infantil, asustado] Ella nos busca todas las noches. [pausa] Él nos esconde."),
    "k_3": (TOMMY, "[susurro infantil, amable] Toma. Es de tu hermano. [pausa] Todavía está bien."),
    "a2_1": (ALEX, "[en voz baja, desconcertado] ¿El que cuida? [pausa] ¿Hablan del hombre alto?"),
    "a2_2": (ALEX, "[voz quebrada, en un susurro] La gorra de Tommy. Entonces sigue vivo. [pausa] Pero... ¿de quién nos esconden?"),
    # Tramos de dia (Actos 1, 2 y 3)
    "d1_inicio": (ALEX, "[en voz baja, preocupado] Cerraron el parque. [pausa] Pero las huellas de Tommy siguen hasta la reja."),
    "d1_horario": (ALEX, "[en voz baja] Abierto de ocho a seis. Prohibido pasar al anochecer. [pausa] Abajo, con marcador: ahora cierran más temprano."),
    "d1_cartel": (ALEX, "[en voz baja, perturbado] Siete fotos de niños, de distintos años. Todos miran hacia arriba. [pausa] Y pegado hace poco: Tommy, nueve años. Visto en el sendero."),
    "d2_inicio": (ALEX, "[en voz baja] El sendero se acabó en un camino de terracería. [pausa] Las huellas siguen."),
    "d2_cartel": (ALEX, "[susurrando] Campamento Willow, dos kilómetros. Cerrado. [pausa] Tallado debajo: no vengan por la noche."),
    "d2_camioneta": (ALEX, "[en voz baja, inquieto] Camioneta del campamento, placa de mil novecientos ochenta y siete. En el asiento, un termo con una R y un dibujo de doce niños tomados de la mano. [pausa] La puerta del conductor está abierta... desde dentro."),
    "d2_huellas": (ALEX, "[en voz baja, con miedo] Las huellas de Tommy se pierden en el camino. A su lado, otras, pequeñas y descalzas. [pausa] Muchas. Todas van hacia el campamento."),
    "d2_radio": (ALEX, "[susurrando] La radio de Ruiz se prendió sola. [pausa] Una canción de niños, muy lejos."),
    "d3_inicio": (ALEX, "[en voz baja] La estación de guardabosques. [pausa] Todo cerrado, y aun así... la antena tiene una luz roja encendida."),
    "d3_cartel": (ALEX, "[en voz baja] Estación Willow Creek. Solo personal autorizado. [pausa] Abajo, a mano: la radio no se apaga nunca. Aunque la desconectes."),
    "d3_buzon": (ALEX, "[en voz baja, inquieto] Un buzón lleno de cartas sin abrir. Todas dirigidas al guardabosques Miller. [pausa] La última es de mil novecientos ochenta y cinco. Es una carta de su hijo."),
    "d3_huellas": (ALEX, "[susurrando] Las huellas de Tommy llegan hasta la puerta. [pausa] Y se detienen. Como si alguien lo hubiera cargado."),
    "d3_radio": (MILLER, "[por radio, entre interferencia, con urgencia] Base... responda... [pausa] No entren a la estación. Ellos ya saben que vienen. [estática]"),
    "k_guia": (TOMMY, "[susurro infantil] Por aquí... no hagas ruido. [pausa] Ella oye."),
    "a2_era1": (ALEX, "[en voz baja] En la pared, tallado: mil novecientos cincuenta y tres. Un nombre rascado, casi borrado."),
    "a2_era2": (ALEX, "[en voz baja, quebrada] Una litera dice Daniel, mil novecientos setenta y uno. La letra es igual a la de la gorra."),
    "a2_era3": (ALEX, "[en voz baja] Doce nombres de mil novecientos ochenta y cinco. Uno está tachado con fuerza."),
    # Recuerdos (uno por muerte) y consejos de la linterna caida
    "rec_1": (ALEX, "[en voz baja, cansado] Mil novecientos cincuenta y tres. Elías, diez años, no volvió del bosque. Su madre lo buscó todas las noches, hasta que ya no pudo más."),
    "rec_2": (ALEX, "[en voz baja] Mil novecientos setenta y uno. Daniel, nueve años, dijo que oía un llanto entre los pinos. Su hermano mayor, de doce, corrió. [pausa] Solo uno volvió a casa."),
    "rec_3": (ALEX, "[en voz baja] Mil novecientos ochenta y cinco. Campamento Willow. Doce niños. La consejera contó las literas: falta una. Nadie recuerda de quién era."),
    "rec_4": (ALEX, "[en voz baja, grave] Guardabosques Miller, día catorce. Nunca hay cuerpos. Los perros se sientan y miran hacia arriba."),
    "rec_5": (ALEX, "[en voz baja] Papá guarda una caja de música en su cuarto. Nunca la abre. Nunca dijo de quién era."),
    "rec_6": (ALEX, "[susurrando] Alguien cuida a los niños que se pierden en el bosque. No sé si es bueno o malo. Nadie lo ha visto de frente."),
    "rec_7": (ALEX, "[voz quebrada] Tommy dibujó a su amigo, el señor muy alto. Abajo escribió: él me cuida. [pausa] Y yo me reía."),
    "rec_8": (ALEX, "[en voz baja, solemne] Una sola vez cada trece años, el bosque abre una puerta. Se abre una sola vez. Y solo para uno."),
    "cons_esbelto": (ALEX, "[en voz baja, jadeando] Aquí me alcanzó el Esbelto. Corrí, y eso le gusta. [pausa] Si me escondo en un arbusto y aguanto la respiración, me pierde."),
    "cons_llorona": (ALEX, "[en voz baja] Aquí me alcanzó su llanto. Alumbré y corrí, y se lanzó contra mí. [pausa] Quedarme quieto y sin luz. No correr. La fogata la frena."),
    "cons_jeff": (ALEX, "[en voz baja, tenso] Aquí me atrapó Jeff. Se ríe antes de llegar. [pausa] La luz lo frena un instante. No darle la espalda."),
    "cons_cordura": (ALEX, "[en voz baja, agotado] Aquí perdí la cabeza. Oía a Tommy y no estaba. [pausa] Hay cosas suyas por el bosque. Y una luz segura ayuda."),
}

H = {"xi-api-key": clave(), "Content-Type": "application/json"}


def pedir(url, body=None, raw=False):
    r = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=H,
                               method="POST" if body is not None else "GET")
    with urllib.request.urlopen(r, timeout=180) as f:
        return f.read() if raw else json.load(f)


def asegurar_voces():
    """Agrega a la cuenta las voces de la biblioteca que aun no estan."""
    mias = {v["voice_id"] for v in pedir(f"{API}/voices")["voices"]}
    for vid, nombre in {ALEX, TOMMY, PAPA, MILLER, CONSEJERA}:
        if vid in mias:
            continue
        d = pedir(f"{API}/shared-voices?page_size=30&language=es&search={urllib.parse.quote(nombre)}")
        v = next(x for x in d["voices"] if x["voice_id"] == vid)
        pedir(f"{API}/voices/add/{v['public_owner_id']}/{vid}", {"new_name": "SDB " + nombre})
        print("  voz agregada:", nombre)


def generar(key, voz, texto):
    body = {"text": texto, "model_id": "eleven_v3", "voice_settings": {"stability": 0.5, "similarity_boost": 0.8}}
    data = pedir(f"{API}/text-to-speech/{voz[0]}?output_format=mp3_44100_128", body, raw=True)
    crudo = os.path.join(OUT, key + ".crudo.mp3")
    final = os.path.join(OUT, key + ".mp3")
    with open(crudo, "wb") as f:
        f.write(data)
    # Mismo volumen para todas las lineas
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", crudo, "-af", "loudnorm=I=-19:TP=-2:LRA=11",
                    "-ar", "44100", "-b:a", "128k", final], check=True)
    os.remove(crudo)


def main():
    os.makedirs(OUT, exist_ok=True)
    todo = "--todo" in sys.argv
    rehacer = set(sys.argv[sys.argv.index("--rehacer") + 1:]) if "--rehacer" in sys.argv else set()
    asegurar_voces()
    usados = 0
    for key, (voz, texto) in LINEAS.items():
        if os.path.exists(os.path.join(OUT, key + ".mp3")) and not todo and key not in rehacer:
            continue
        generar(key, voz, texto)
        usados += len(texto)
        print(f"  ok {key}")
    print(f"Listo. Caracteres usados: {usados}")


if __name__ == "__main__":
    main()

