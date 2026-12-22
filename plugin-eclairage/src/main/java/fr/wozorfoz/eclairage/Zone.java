package fr.wozorfoz.eclairage;

import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.data.type.Light;

import org.bukkit.entity.Display;
import org.bukkit.entity.Entity;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * Une zone éclairée : une grille de blocs de lumière invisibles posée sur la couche du haut d'une boîte.
 * Seules les cases vides (air ou lumière déjà posée par le plugin) reçoivent un bloc : rien d'autre n'est
 * jamais remplacé.
 */
final class Zone {
    final String nom;
    final String monde;
    final int x1, y1, z1, x2, y2, z2;   // coins rangés (x1 <= x2…)
    int espacement;
    int niveau;                          // niveau affiché (0 à 15)
    String groupe = "";

    // projecteur : tache de lumière au sol (points choisis) et optique qui s'illumine
    List<int[]> pointsPerso;             // null pour une zone en grille
    UUID optique;
    boolean suivi;                       // une poursuite suit un joueur : sa tache fixe est éteinte

    // fondu en cours
    int cible = -1;
    int pasTicks;
    long prochain;

    // flash : niveau à retrouver, fin du coup de lumière, durée de la redescente
    int avantFlash = -1;
    long finFlash;
    int descente;

    /** Niveau « normal », hors fondu et hors flash : celui qu'on sauvegarde et qu'on retient dans les ambiances. */
    int niveauStable() {
        return avantFlash >= 0 ? avantFlash : cible >= 0 ? cible : niveau;
    }

    /** Coup de lumière : `fort` tout de suite, pendant `duree` ticks, puis retour au niveau d'avant en `descente` ticks. */
    void flash(int fort, int duree, int descente, long maintenant) {
        if (avantFlash < 0) avantFlash = cible >= 0 ? cible : niveau;
        cible = -1;
        appliquer(Math.max(0, Math.min(15, fort)));
        finFlash = maintenant + Math.max(1, duree);
        this.descente = descente;
    }

    Zone(String nom, String monde, int ax, int ay, int az, int bx, int by, int bz, int espacement, int niveau) {
        this.nom = nom;
        this.monde = monde;
        this.x1 = Math.min(ax, bx);
        this.y1 = Math.min(ay, by);
        this.z1 = Math.min(az, bz);
        this.x2 = Math.max(ax, bx);
        this.y2 = Math.max(ay, by);
        this.z2 = Math.max(az, bz);
        this.espacement = Math.max(1, espacement);
        this.niveau = niveau;
    }

    /** Points de la grille, sur la couche du haut, centrés dans la zone. */
    List<Block> points() {
        World w = Bukkit.getWorld(monde);
        List<Block> l = new ArrayList<>();
        if (w == null || suivi) return l;
        if (pointsPerso != null) {
            for (int[] p : pointsPerso) l.add(w.getBlockAt(p[0], p[1], p[2]));
            return l;
        }
        int ox = x1 + ((x2 - x1) % espacement) / 2, oz = z1 + ((z2 - z1) % espacement) / 2;
        for (int x = ox; x <= x2; x += espacement) {
            for (int z = oz; z <= z2; z += espacement) {
                l.add(w.getBlockAt(x, y2, z));
            }
        }
        return l;
    }

    /** Applique un niveau à tous les points (0 = retire les blocs de lumière). Renvoie le nombre de points utilisés. */
    int appliquer(int n) {
        niveau = Math.max(0, Math.min(15, n));
        int utilises = 0;
        for (Block b : points()) {
            Material t = b.getType();
            if (t != Material.AIR && t != Material.CAVE_AIR && t != Material.LIGHT) continue;
            utilises++;
            if (niveau == 0) {
                if (t == Material.LIGHT) b.setType(Material.AIR, false);
                continue;
            }
            Light data = (Light) Material.LIGHT.createBlockData();
            data.setLevel(niveau);
            if (t != Material.LIGHT || ((Light) b.getBlockData()).getLevel() != niveau) b.setBlockData(data, false);
        }
        majOptique();
        return utilises;
    }

    boolean estProjecteur() {
        return optique != null;
    }

    /** L'optique du projecteur brille à proportion du niveau ; éteinte, elle reprend la lumière ambiante. */
    void majOptique() {
        if (optique == null) return;
        Entity e = Bukkit.getEntity(optique);
        if (!(e instanceof Display d)) return;
        d.setBrightness(niveau > 0 ? new Display.Brightness(niveau, 15) : null);
    }

    /** Lance un fondu vers `vers` en `ticks` ticks : un niveau à la fois, à intervalles réguliers. */
    void fondu(int vers, int ticks, long maintenant) {
        avantFlash = -1;   // un nouvel ordre remplace un flash en cours
        vers = Math.max(0, Math.min(15, vers));
        int ecart = Math.abs(vers - niveau);
        if (ticks <= 0 || ecart == 0) {
            cible = -1;
            appliquer(vers);
            return;
        }
        cible = vers;
        pasTicks = Math.max(1, ticks / ecart);
        prochain = maintenant;
    }

    /** Une étape du fondu si c'est le moment. */
    void tick(long maintenant) {
        if (avantFlash >= 0 && maintenant >= finFlash) {
            int v = avantFlash;
            avantFlash = -1;
            fondu(v, descente, maintenant);
        }
        if (cible < 0 || maintenant < prochain) return;
        appliquer(niveau + Integer.signum(cible - niveau));
        prochain = maintenant + pasTicks;
        if (niveau == cible) cible = -1;
    }
}
