package fr.wozorfoz.sequenceur;

import net.kyori.adventure.text.Component;
import org.bukkit.Bukkit;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabExecutor;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.entity.Player;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.FileWriter;
import java.io.IOException;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.logging.Level;

/**
 * Séquenceur du concert : lance la musique (pv-addon-enceintes) et exécute les actions d'une timeline au bon moment.
 *
 * Le temps vient de l'horloge réelle (comme la musique chez les joueurs) et il est recalculé depuis le départ à
 * chaque tick : pas de dérive, et si le serveur ralentit les actions en retard partent dès que possible, dans l'ordre.
 */
public final class SequenceurPlugin extends JavaPlugin implements TabExecutor {

    private final Map<String, Timeline> timelines = new LinkedHashMap<>();
    private Map<String, List<String>> groupes = new LinkedHashMap<>();
    private final Map<String, List<String>> setlists = new LinkedHashMap<>();
    private final Map<String, Long> pausesSetlist = new LinkedHashMap<>();

    // show en cours
    private Timeline courante;
    private boolean musique;          // la musique tourne (sinon : répétition, ou reprise sans musique)
    private boolean repetition;       // affiche le temps en barre d'action
    private long departNs;            // instant réel du « 0:00 » du morceau
    private long pauseMs = -1;        // temps du morceau au moment de la pause (-1 = pas en pause)
    private int index;                // prochaine action
    private final Deque<String> suite = new ArrayDeque<>();   // morceaux restants de la setlist
    private long pauseEntre;          // ms de temps mort entre deux morceaux
    private long attenteJusqua;       // ns : prochain morceau de la setlist
    private final List<String> journal = new ArrayList<>();
    private long retardMax;
    private int sautes;

    // enchaînements : un morceau est préparé en silence avant de partir, pour démarrer sans délai
    private Timeline enAttente;       // départ différé, le temps que la musique soit prête
    private long attenteDepuis;       // instant de départ dans ce morceau
    private long departPrevu;         // ns
    private String prete = "";        // options du dernier morceau préparé
    private long preparerA;           // ns : quand préparer le morceau suivant (0 = rien à faire)

    @Override
    public void onEnable() {
        saveDefaultConfig();
        new File(getDataFolder(), "timelines").mkdirs();
        charger(Bukkit.getConsoleSender());
        var c = getCommand("seq");
        if (c != null) {
            c.setExecutor(this);
            c.setTabCompleter(this);
        }
        getServer().getScheduler().runTaskTimer(this, this::boucle, 1L, 1L);
    }

    @Override
    public void onDisable() {
        if (courante != null) arreter(Bukkit.getConsoleSender(), true);
    }

    // ---------------------------------------------------------------- chargement

    private void charger(CommandSender s) {
        reloadConfig();
        groupes = Timeline.groupes(getConfig().getConfigurationSection("groupes"));
        setlists.clear();
        pausesSetlist.clear();
        ConfigurationSection sl = getConfig().getConfigurationSection("setlists");
        if (sl != null) {
            for (String k : sl.getKeys(false)) {
                setlists.put(k, sl.getStringList(k + ".morceaux"));
                pausesSetlist.put(k, Math.round(sl.getDouble(k + ".pause", 5) * 1000));
            }
        }
        timelines.clear();
        File[] fs = new File(getDataFolder(), "timelines").listFiles((d, n) -> n.endsWith(".yml") || n.endsWith(".yaml"));
        int erreurs = 0;
        if (fs != null) {
            java.util.Arrays.sort(fs);
            for (File f : fs) {
                Timeline t = Timeline.lire(f, groupes);
                timelines.put(t.nom, t);
                for (String e : t.erreurs) {
                    erreurs++;
                    s.sendMessage("§c[Séquenceur] " + f.getName() + " : " + e);
                }
            }
        }
        s.sendMessage("§6[Séquenceur] §a" + timelines.size() + " timeline(s), " + setlists.size() + " setlist(s) chargée(s)"
                + (erreurs > 0 ? " §c— " + erreurs + " erreur(s) ci-dessus" : "") + "§a.");
    }

    private long offsetGlobal() {
        return getConfig().getLong("offset", 0);
    }

    // ---------------------------------------------------------------- show

    /** Temps du morceau (ms) côté effets : temps réel écoulé moins les décalages. */
    private long tempsEffets() {
        if (pauseMs >= 0) return pauseMs;
        long reel = (System.nanoTime() - departNs) / 1_000_000L;
        return reel - offsetGlobal() - (courante == null ? 0 : courante.offset);
    }

    private void lancer(CommandSender s, Timeline t, long depuis, boolean rep) {
        lancer(s, t, depuis, rep, false);
    }

    /** Options de lecture transmises à l'enceinte ; l'enchaînement est connu d'avance, le fondu est donc exact. */
    private String options(Timeline t, long depuis) {
        String o = " piste=" + t.piste;
        if (depuis > 0) o += " depuis=" + depuis / 1000.0;
        if (!suite.isEmpty() && t.enchainer > depuis) o += " sortie=" + t.enchainer / 1000.0 + " fondu=" + t.fondu / 1000.0;
        return o;
    }

    private void preparer(Timeline t, long depuis) {
        if (t.piste.isEmpty() || t.enceinte.isEmpty()) return;
        prete = t.enceinte + options(t, depuis);
        commande("enceinte preparer " + prete);
    }

    /** Départ demandé par la régie : laisse quelques secondes à la musique pour se charger si elle n'est pas prête. */
    private void demarrer(CommandSender s, Timeline t, long depuis, boolean rep) {
        enAttente = null;
        if (rep || t.piste.isEmpty() || t.enceinte.isEmpty() || prete.equals(t.enceinte + options(t, depuis))) {
            lancer(s, t, depuis, rep);
            return;
        }
        if (courante != null) arreter(s, false);
        preparer(t, depuis);
        double sec = Math.max(0, getConfig().getDouble("preparation", 3));
        enAttente = t;
        attenteDepuis = depuis;
        departPrevu = System.nanoTime() + Math.round(sec * 1e9);
        s.sendMessage("§6[Séquenceur] §7Chargement de " + t.nom + ", départ dans " + Math.round(sec) + " s.");
    }

    /** « a+b+c » ou le nom d'une setlist : ses morceaux, sinon null. */
    private List<String> morceaux(String nom) {
        if (setlists.containsKey(nom)) return setlists.get(nom);
        return nom.contains("+") && !timelines.containsKey(nom) ? List.of(nom.split("\\+")) : null;
    }

    private void lancer(CommandSender s, Timeline t, long depuis, boolean rep, boolean relais) {
        if (courante != null) arreter(s, false);
        courante = t;
        repetition = rep;
        pauseMs = -1;
        journal.clear();
        retardMax = 0;
        sautes = 0;
        index = 0;
        while (index < t.actions.size() && t.actions.get(index).ms() < depuis) index++;
        musique = !rep && (depuis == 0 || !t.piste.isEmpty()) && !t.enceinte.isEmpty();
        // le temps des effets = réel - décalages ; on cale le départ pour que tempsEffets() == depuis maintenant
        departNs = System.nanoTime() - (depuis + offsetGlobal() + t.offset) * 1_000_000L;
        if (musique) commande("enceinte jouer " + t.enceinte + (t.piste.isEmpty() ? "" : options(t, depuis) + (relais ? " relais" : "")));
        prete = "";
        preparerA = suite.isEmpty() || rep ? 0 : System.nanoTime() + 3_000_000_000L;
        journal.add("Départ " + LocalDateTime.now() + " : " + t.nom + (rep ? " (répétition)" : "")
                + (depuis > 0 ? " depuis " + Timeline.format(depuis) : "") + ", décalage " + (offsetGlobal() + t.offset) + " ms");
        s.sendMessage("§6[Séquenceur] §a▶ " + t.nom + (rep ? " §7(répétition, sans musique)" : "")
                + (depuis > 0 ? " §7depuis " + Timeline.format(depuis) : "")
                + (!rep && depuis > 0 && t.piste.isEmpty() && !t.enceinte.isEmpty() ? " §e— sans musique (ajoute « piste: » à la timeline pour démarrer en cours de morceau)" : "")
                + (!rep && t.enceinte.isEmpty() ? " §e— aucune enceinte indiquée dans la timeline" : ""));
    }

    private void boucle() {
        if (enAttente != null) {
            if (System.nanoTime() < departPrevu) return;
            Timeline t = enAttente;
            enAttente = null;
            lancer(Bukkit.getConsoleSender(), t, attenteDepuis, false);
            return;
        }
        if (courante == null) {
            if (!suite.isEmpty() && System.nanoTime() >= attenteJusqua) suivant(Bukkit.getConsoleSender());
            return;
        }
        if (pauseMs >= 0) return;
        long t = tempsEffets();
        if (preparerA > 0 && System.nanoTime() >= preparerA) {
            preparerA = 0;
            String n = suite.pollFirst();           // les options du suivant dépendent de ce qui vient après lui
            Timeline x = timelines.get(n);
            if (x != null) preparer(x, 0);
            suite.addFirst(n);
        }
        // enchaînement : le suivant part pendant que la musique de celui-ci finit
        if (courante.enchainer > 0 && !suite.isEmpty() && !repetition
                && t + offsetGlobal() + courante.offset >= courante.enchainer) {
            Timeline fini = courante;
            Timeline x = timelines.get(suite.pollFirst());
            journal.add("Enchaînement à " + Timeline.format(t) + (x == null ? " : morceau suivant introuvable" : " vers " + x.nom));
            ecrireJournal();
            boolean relais = musique && x != null && x.enceinte.equalsIgnoreCase(fini.enceinte) && !x.piste.isEmpty();
            if (x != null) {
                courante = null;
                lancer(Bukkit.getConsoleSender(), x, 0, false, relais);
                return;
            }
        }
        int max = Math.max(1, getConfig().getInt("max-actions-par-tick", 40));
        int faites = 0;
        List<Timeline.Action> a = courante.actions;
        while (index < a.size() && a.get(index).ms() <= t && faites < max) {
            Timeline.Action x = a.get(index++);
            long retard = t - x.ms();
            if (retard > 1000 && (x.commande().startsWith("pyro feu") || x.commande().startsWith("pyro confettis"))) {
                sautes++;
                journal.add("Sauté (retard " + retard + " ms) " + Timeline.format(x.ms()) + " : " + x.commande());
                continue;
            }
            if (retard > 100) journal.add("Retard " + retard + " ms à " + Timeline.format(x.ms()) + " : " + x.commande());
            retardMax = Math.max(retardMax, retard);
            commande(x.commande());
            faites++;
        }
        if (repetition && tickCompteur++ % 2 == 0) {
            Component barre = Component.text("§6Séquenceur §f" + Timeline.format(t) + " §7/ " + Timeline.format(courante.fin()));
            for (Player p : Bukkit.getOnlinePlayers()) if (p.hasPermission("sequenceur.regie")) p.sendActionBar(barre);
        }
        if (index >= a.size() && t >= courante.fin() + 500) {
            Timeline fini = courante;
            ecrireJournal();
            courante = null;
            getLogger().info("Fin de " + fini.nom + " (retard max " + retardMax + " ms, " + sautes + " action(s) sautée(s)).");
            if (!suite.isEmpty()) attenteJusqua = System.nanoTime() + pauseEntre * 1_000_000L;
        }
    }

    private long tickCompteur;

    private void commande(String c) {
        try {
            Bukkit.dispatchCommand(Bukkit.getConsoleSender(), c);
        } catch (RuntimeException e) {
            getLogger().log(Level.WARNING, "Commande en erreur : " + c, e);
            journal.add("Erreur : " + c + " — " + e.getMessage());
        }
    }

    private void suivant(CommandSender s) {
        String n = suite.pollFirst();
        if (n == null) return;
        Timeline t = timelines.get(n);
        if (t == null) {
            s.sendMessage("§c[Séquenceur] Morceau « " + n + " » de la setlist introuvable, on passe.");
            if (!suite.isEmpty()) attenteJusqua = System.nanoTime();
            return;
        }
        lancer(s, t, 0, false);
    }

    private void arreter(CommandSender s, boolean urgence) {
        Timeline t = courante;
        if (t != null && musique && !t.enceinte.isEmpty()) commande("enceinte stop " + t.enceinte);
        if (t != null) {
            journal.add("Arrêt à " + Timeline.format(tempsEffets()) + (urgence ? " (stop)" : ""));
            ecrireJournal();
        }
        courante = null;
        musique = false;
        pauseMs = -1;
        if (urgence) {
            suite.clear();
            enAttente = null;
            preparerA = 0;
            prete = "";
            for (String c : getConfig().getStringList("arret")) commande(c.startsWith("/") ? c.substring(1) : c);
        }
    }

    private void ecrireJournal() {
        if (journal.isEmpty() || courante == null) return;
        File d = new File(getDataFolder(), "journal");
        d.mkdirs();
        String nom = LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyy-MM-dd_HH-mm-ss")) + "_" + courante.nom + ".log";
        journal.add("Retard maximal : " + retardMax + " ms ; actions sautées : " + sautes);
        try (FileWriter w = new FileWriter(new File(d, nom))) {
            for (String l : journal) w.write(l + "\n");
        } catch (IOException e) {
            getLogger().warning("Journal non écrit : " + e.getMessage());
        }
        journal.clear();
    }

    // ---------------------------------------------------------------- commandes

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (a.length == 0 || a[0].equalsIgnoreCase("aide")) {
            aide(s);
            return true;
        }
        String sous = a[0].toLowerCase(Locale.ROOT);
        if (sous.equals("reload") || sous.equals("recharger")) {
            if (!s.hasPermission("sequenceur.admin")) {
                s.sendMessage("§cPermission sequenceur.admin requise.");
                return true;
            }
            charger(s);
            return true;
        }
        switch (sous) {
            case "play", "jouer", "rehearse", "repeter" -> {
                if (a.length < 2) {
                    s.sendMessage("§c/seq " + sous + " <morceau|setlist> [depuis m:ss]");
                    return true;
                }
                boolean rep = sous.equals("rehearse") || sous.equals("repeter");
                long depuis = 0;
                if (a.length >= 3) {
                    try {
                        depuis = Timeline.temps(a[2]);
                    } catch (RuntimeException e) {
                        s.sendMessage("§cTemps mal écrit : " + a[2]);
                        return true;
                    }
                }
                List<String> liste = rep ? null : morceaux(a[1]);
                if (liste != null) {
                    for (String n : liste) if (!timelines.containsKey(n)) {
                        s.sendMessage("§cTimeline « " + n + " » introuvable. §7/seq list");
                        return true;
                    }
                    if (liste.isEmpty()) {
                        s.sendMessage("§cCette setlist est vide (setlists dans config.yml).");
                        return true;
                    }
                    if (courante != null) arreter(s, false);
                    suite.clear();
                    suite.addAll(liste);
                    pauseEntre = pausesSetlist.getOrDefault(a[1], 5000L);
                    demarrer(s, timelines.get(suite.pollFirst()), depuis, false);
                    return true;
                }
                Timeline t = timelines.get(a[1]);
                if (t == null) {
                    s.sendMessage("§cAucune timeline ni setlist « " + a[1] + " ». §7/seq list");
                    return true;
                }
                suite.clear();
                demarrer(s, t, depuis, rep);
            }
            case "prepare", "preparer" -> {
                if (a.length < 2) {
                    s.sendMessage("§c/seq prepare <morceau|setlist|a+b>");
                    return true;
                }
                if (courante != null || enAttente != null) {
                    s.sendMessage("§cUn show est en cours.");
                    return true;
                }
                List<String> liste = morceaux(a[1]);
                Timeline t = timelines.get(liste == null ? a[1] : liste.isEmpty() ? "" : liste.get(0));
                if (t == null) {
                    s.sendMessage("§cAucune timeline ni setlist « " + a[1] + " ». §7/seq list");
                    return true;
                }
                suite.clear();
                if (liste != null) suite.addAll(liste.subList(1, liste.size()));
                preparer(t, 0);
                suite.clear();
                s.sendMessage(t.piste.isEmpty() ? "§eCette timeline n'a pas de « piste: », rien à préparer."
                        : "§6[Séquenceur] §a" + t.nom + " se prépare : §e/seq play " + a[1] + " §apartira sans attendre.");
            }
            case "pause" -> {
                if (courante == null || pauseMs >= 0) {
                    s.sendMessage("§cRien à mettre en pause.");
                    return true;
                }
                pauseMs = tempsEffets();
                if (musique) commande("enceinte stop " + courante.enceinte);
                musique = false;
                s.sendMessage("§6[Séquenceur] §e⏸ " + Timeline.format(pauseMs) + " §7(la musique est arrêtée : elle ne reprendra pas en cours de morceau)");
            }
            case "resume", "reprendre" -> {
                if (courante == null || pauseMs < 0) {
                    s.sendMessage("§cAucun show en pause.");
                    return true;
                }
                long p = pauseMs;
                pauseMs = -1;
                departNs = System.nanoTime() - (p + offsetGlobal() + courante.offset) * 1_000_000L;
                s.sendMessage("§6[Séquenceur] §a▶ reprise à " + Timeline.format(p) + " §7(sans musique)");
            }
            case "stop" -> {
                boolean rien = courante == null && enAttente == null && suite.isEmpty();
                arreter(s, true);
                s.sendMessage(rien ? "§6[Séquenceur] §7Aucun show en cours ; commandes d'arrêt exécutées."
                        : "§6[Séquenceur] §c■ Show arrêté, scène remise à zéro.");
            }
            case "next", "suivant" -> {
                if (suite.isEmpty()) {
                    s.sendMessage("§cPas de morceau suivant dans la setlist.");
                    return true;
                }
                enAttente = null;
                if (courante != null) arreter(s, false);
                suivant(s);
            }
            case "seek", "aller" -> {
                if (courante == null || a.length < 2) {
                    s.sendMessage("§c/seq seek <m:ss> §7(pendant un show)");
                    return true;
                }
                long v;
                try {
                    v = Timeline.temps(a[1]);
                } catch (RuntimeException e) {
                    s.sendMessage("§cTemps mal écrit : " + a[1]);
                    return true;
                }
                lancer(s, courante, v, true);
            }
            case "offset", "decalage" -> {
                if (a.length < 2) {
                    s.sendMessage("§6[Séquenceur] §7Décalage global : §f" + offsetGlobal() + " ms §7(+ = effets plus tard)");
                    return true;
                }
                try {
                    long v = Long.parseLong(a[1]);
                    getConfig().set("offset", v);
                    saveConfig();
                    s.sendMessage("§6[Séquenceur] §aDécalage global : " + v + " ms (pris en compte tout de suite).");
                } catch (NumberFormatException e) {
                    s.sendMessage("§cNombre de millisecondes attendu.");
                }
            }
            case "list", "liste" -> {
                s.sendMessage("§6Timelines :");
                for (Timeline t : timelines.values()) {
                    s.sendMessage("§e" + t.nom + " §7" + Timeline.format(t.fin()) + ", " + t.actions.size() + " commandes"
                            + (t.enceinte.isEmpty() ? ", sans enceinte" : ", enceinte " + t.enceinte)
                            + (t.offset != 0 ? ", décalage " + t.offset + " ms" : "")
                            + (t.erreurs.isEmpty() ? "" : " §c(" + t.erreurs.size() + " erreur(s))"));
                }
                if (!setlists.isEmpty()) s.sendMessage("§6Setlists : §e" + String.join(", ", setlists.keySet()));
                if (courante != null) s.sendMessage("§aEn cours : " + courante.nom + " à " + Timeline.format(tempsEffets())
                        + (pauseMs >= 0 ? " (pause)" : ""));
            }
            default -> aide(s);
        }
        return true;
    }

    private void aide(CommandSender s) {
        s.sendMessage("§6WzSéquenceur");
        s.sendMessage("§e/seq play <morceau|setlist|a+b> [depuis] §7: musique + effets, morceaux enchaînés avec « + »");
        s.sendMessage("§e/seq prepare <morceau|setlist|a+b> §7: charge la musique d'avance, pour un départ immédiat");
        s.sendMessage("§e/seq rehearse <morceau> [depuis] §7: répétition sans musique, temps affiché en barre d'action");
        s.sendMessage("§e/seq pause §7| §eresume §7| §estop §7(arrêt d'urgence + remise à zéro) §7| §enext §7| §eseek <m:ss>");
        s.sendMessage("§e/seq offset [ms] §7| §elist §7| §ereload");
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> c = new ArrayList<>();
        if (a.length == 1) c.addAll(List.of("play", "prepare", "rehearse", "pause", "resume", "stop", "next", "seek", "offset", "list", "reload"));
        else if (a.length == 2 && List.of("play", "jouer", "prepare", "rehearse", "repeter").contains(a[0].toLowerCase(Locale.ROOT))) {
            c.addAll(timelines.keySet());
            if (!a[0].startsWith("re")) c.addAll(setlists.keySet());
        }
        String d = a[a.length - 1].toLowerCase(Locale.ROOT);
        c.removeIf(x -> !x.toLowerCase(Locale.ROOT).startsWith(d));
        return c;
    }
}
