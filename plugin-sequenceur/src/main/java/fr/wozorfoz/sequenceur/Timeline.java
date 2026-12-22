package fr.wozorfoz.sequenceur;

import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;

import java.io.File;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;

/**
 * Une timeline : un morceau, son enceinte, son décalage et ses actions datées.
 * Tout est lu et trié au chargement ; pendant le show, on ne fait qu'avancer dans la liste.
 */
final class Timeline {

    /** Une commande à exécuter à `ms` millisecondes du début du morceau. */
    record Action(long ms, String commande, int numero) { }

    final String nom;
    String enceinte = "";
    long offset;          // ms, s'ajoute au décalage global
    String piste = "";    // morceau à jouer sur l'enceinte : n° dans sa playlist, ou lien (vide = playlist entière)
    long enchainer;       // ms : dans une setlist, le morceau suivant démarre à cet instant (0 = à la fin)
    long fondu;           // ms : fondu de sortie de la musique à partir de cet instant
    long duree;           // ms (0 = fin à la dernière action)
    final List<Action> actions = new ArrayList<>();
    final List<String> erreurs = new ArrayList<>();

    Timeline(String nom) {
        this.nom = nom;
    }

    /** "m:ss.cc", "ss.cc", "123t" (ticks) ou un nombre de millisecondes. */
    static long temps(Object v) {
        if (v instanceof Number n) return n.longValue();
        String s = String.valueOf(v).trim().replace(',', '.');
        if (s.isEmpty()) throw new IllegalArgumentException("temps vide");
        if (s.endsWith("t")) return Math.round(Double.parseDouble(s.substring(0, s.length() - 1)) * 50);
        String[] p = s.split(":");
        double sec = 0;
        for (String x : p) sec = sec * 60 + Double.parseDouble(x);
        if (sec < 0) throw new IllegalArgumentException("temps négatif");
        return Math.round(sec * 1000);
    }

    static String format(long ms) {
        long a = Math.abs(ms);
        return (ms < 0 ? "-" : "") + String.format("%d:%02d.%02d", a / 60000, (a / 1000) % 60, (a % 1000) / 10);
    }

    static Timeline lire(File f, Map<String, List<String>> groupes) {
        String nom = f.getName().replaceFirst("\\.ya?ml$", "");
        Timeline t = new Timeline(nom);
        YamlConfiguration y = new YamlConfiguration();
        try {
            y.load(f);
        } catch (Exception e) {
            t.erreurs.add("fichier illisible : " + e.getMessage().split("\n")[0]);
            return t;
        }
        t.enceinte = y.getString("enceinte", "");
        t.offset = y.getLong("offset", 0);
        t.piste = String.valueOf(y.get("piste", "")).trim();
        try {
            if (y.contains("enchainer")) t.enchainer = temps(y.getString("enchainer"));
        } catch (RuntimeException e) {
            t.erreurs.add("enchainer mal écrit : " + y.get("enchainer"));
        }
        t.fondu = Math.round(Math.max(0, y.getDouble("fondu", 0)) * 1000);
        try {
            if (y.contains("duree")) t.duree = temps(y.get("duree"));
        } catch (RuntimeException e) {
            t.erreurs.add("durée mal écrite : " + y.get("duree"));
        }
        List<Map<?, ?>> liste = y.getMapList("actions");
        int n = 0;
        for (Map<?, ?> m : liste) {
            n++;
            Object tv = m.get("t");
            long ms;
            try {
                ms = temps(tv);
            } catch (RuntimeException e) {
                t.erreurs.add("action n°" + n + " : temps mal écrit « " + tv + " »");
                continue;
            }
            List<String> cmds = new ArrayList<>();
            Object c = m.get("commande");
            if (c != null) cmds.add(String.valueOf(c));
            Object cs = m.get("commandes");
            if (cs instanceof List<?> l) for (Object x : l) cmds.add(String.valueOf(x));
            Object g = m.get("groupe");
            if (g != null) {
                List<String> gl = groupes.get(String.valueOf(g));
                if (gl == null) {
                    t.erreurs.add("action n°" + n + " : groupe inconnu « " + g + " »");
                    continue;
                }
                cmds.addAll(gl);
            }
            if (cmds.isEmpty()) {
                t.erreurs.add("action n°" + n + " (" + tv + ") : ni commande, ni commandes, ni groupe");
                continue;
            }
            for (String cmd : cmds) {
                cmd = cmd.trim();
                if (cmd.startsWith("/")) cmd = cmd.substring(1);
                if (!cmd.isEmpty()) t.actions.add(new Action(ms, cmd, n));
            }
        }
        t.actions.sort(Comparator.comparingLong(Action::ms)); // tri stable : l'ordre du fichier est gardé à temps égal
        return t;
    }

    long fin() {
        long dernier = actions.isEmpty() ? 0 : actions.get(actions.size() - 1).ms();
        return Math.max(duree, dernier);
    }

    static Map<String, List<String>> groupes(ConfigurationSection s) {
        Map<String, List<String>> g = new java.util.LinkedHashMap<>();
        if (s == null) return g;
        for (String k : s.getKeys(false)) {
            List<String> l = s.isList(k) ? s.getStringList(k) : List.of(String.valueOf(s.get(k)));
            g.put(k, l);
        }
        return g;
    }
}
