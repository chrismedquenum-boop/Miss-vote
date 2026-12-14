from flask import Flask, render_template_string, request, redirect
import sqlite3

app = Flask(__name__)

def init_db():
    conn = sqlite3.connect('votes.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS candidates
                 (id INTEGER PRIMARY KEY, nom TEXT, age INTEGER, ville TEXT, photo TEXT, votes INTEGER DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS votes_ip
                 (ip TEXT, candidate_id INTEGER, PRIMARY KEY(ip, candidate_id))''')
    c.execute("SELECT COUNT(*) FROM candidates")
    if c.fetchone()[0] == 0:
        exemples = [
    ("Ashley", 19, "Cotonou", "https://i.postimg.cc/9X8kRMjw/Ashley.jpg"),
    ("Joyce", 21, "Porto-Novo", "https://i.postimg.cc/50MVrttg/Joyce.jpg"),
    ("Nice", 20, "Abomey-Calavi", "https://i.postimg.cc/65PFSQj8/Nice.jpg"),
    ("Tisna", 22, "Parakou", "https://i.postimg.cc/FRh6ckRc/Tisna.jpg"),
]
        c.executemany("INSERT INTO candidates (nom, age, ville, photo) VALUES (?,?,?,?)", exemples)
    conn.commit()
    conn.close()

init_db()

HTML_BASE = """
<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Miss 2027 - Votez !</title>
<style>
body{font-family:Arial;background:#1a1a2e;margin:0;padding:15px;text-align:center;color:white}
h1{color:#FFD700;font-size:30px}
p{color:white}
.grid{display:grid;grid-template-columns:repeat(4, 1fr);gap:15px;justify-content:center}
.card{background:white;color:black;border-radius:15px;box-shadow:0 4px 10px #000;width:100%;padding:10px;box-sizing:border-box}
.card img{width:100%;height:220px;object-fit:cover;border-radius:10px}
.card h2{margin:10px 0 5px;font-size:18px}
.votes{font-size:18px;font-weight:bold;color:#d63384}
.btn{display:block;background:#d63384;color:white;padding:10px;border-radius:10px;text-decoration:none;font-weight:bold;margin-top:10px;font-size:14px}
.btn:hover{background:#a61e66}
.copie{background:#eee;padding:8px;border-radius:8px;font-size:11px;word-break:break-all;color:black}

/* Sur téléphone : 2 par ligne au lieu d'1 */
@media (max-width: 700px){
  .grid{grid-template-columns:repeat(2, 1fr);gap:10px}
  .card img{height:160px}
  h1{font-size:24px}
}
</style>
<body>
<h1>Miss 2027</h1>
<p>Votez pour votre candidate preferee - 1 clic = 1 vote</p>
{{ contenu }}

<footer style="margin-top:40px; padding:20px; background:#1a1a2e; color:white; text-align:center; border-top:2px solid #FFD700;">
    <p style="margin:5px; font-weight:bold; font-size:16px;">Réalisé par QUENUM Chrismed</p>
    <p style="margin:5px; font-size:14px;">📞 Contact : 0156347050</p>
    <p style="margin:5px; font-size:12px; color:#ccc;">Concours Miss - 1 vote = 115 FCFA - Paiement MTN MoMo / Moov Money</p>
</footer>

</body>

"""

@app.route('/')
def accueil():
    conn = sqlite3.connect('votes.db')
    c = conn.cursor()
    c.execute("SELECT * FROM candidates ORDER BY votes DESC")
    candidates = c.fetchall()
    conn.close()
    cartes = ""
    for cand in candidates:
        id_, nom, age, ville, photo, votes = cand
        link = request.host_url + f"voter/{id_}"
        cartes += f"""
        <div class="card">
            <img src="{photo}">
            <h2>{nom}</h2>
            <p>{age} ans - {ville}</p>
            <div class="votes">{votes} votes</div>
            <a class="btn" href="/voter/{id_}">VOTER POUR {nom.split()[0].upper()}</a>
            <p>Partage son lien :</p>
            <div class="copie">{link}</div>
        </div>
        """
    return render_template_string(HTML_BASE.replace("{{ contenu }}", f'<div class="grid">{cartes}</div>'))

@app.route('/voter/<int:candidate_id>')
def voter(candidate_id):
    ip = request.remote_addr
    conn = sqlite3.connect('votes.db')
    c = conn.cursor()
    c.execute("SELECT * FROM votes_ip WHERE ip=? AND candidate_id=?", (ip, candidate_id))
    deja = c.fetchone()
    c.execute("SELECT nom, votes FROM candidates WHERE id=?", (candidate_id,))
    cand = c.fetchone()
    if not cand:
        return "Candidate introuvable"
    if deja:
        msg = f"Tu as deja vote pour {cand[0]} ! Merci"
    else:
        c.execute("INSERT INTO votes_ip VALUES (?,?)", (ip, candidate_id))
        c.execute("UPDATE candidates SET votes = votes + 1 WHERE id=?", (candidate_id,))
        conn.commit()
        c.execute("SELECT votes FROM candidates WHERE id=?", (candidate_id,))
        nouveau = c.fetchone()[0]
        msg = f"Merci ! Ton vote pour {cand[0]} est compte ! Elle a maintenant {nouveau} votes"
    conn.close()
    contenu = f"<h2>{msg}</h2><a class='btn' href='/'>Retour voir le classement</a>"
    return render_template_string(HTML_BASE.replace("{{ contenu }}", contenu))
MOT_DE_PASSE_ADMIN = "chrismed123"
@app.route('/admin')
def admin():
    mot = request.args.get('mot', '')
    if mot != MOT_DE_PASSE_ADMIN:
        return """
        <h2 style="text-align:center">Page Admin - Reserve a QUENUM Chrismed</h2>
        <form style="text-align:center" method="GET">
            <input type="password" name="mot" placeholder="Mot de passe" style="padding:10px;border-radius:8px">
            <button style="padding:10px;background:#d63384;color:white;border:none;border-radius:8px">Entrer</button>
        </form>
        """
    conn = sqlite3.connect('votes.db')
    c = conn.cursor()
    c.execute("SELECT id, nom, votes FROM candidates ORDER BY votes DESC")
    lignes = c.fetchall()
    conn.close()
    total = sum([l[2] for l in lignes])
    html = f"<h1 style='text-align:center'>Resultats - Total : {total} votes</h1>"
    html += f"<p style='text-align:center'>Total argent : {total * 115} FCFA</p>"
    html += "<table border=1 style='margin:auto;width:80%;text-align:center;font-size:18px'><tr><th>Candidate</th><th>Votes</th><th>Argent</th></tr>"
    for id_, nom, votes in lignes:
        html += f"<tr><td>{nom}</td><td><b>{votes}</b></td><td>{votes * 115} F</td></tr>"
    html += "</table><p style='text-align:center'><a href='/'>Retour au site</a></p>"
    return html
    
import os
if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

