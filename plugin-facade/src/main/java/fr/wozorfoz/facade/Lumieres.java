package fr.wozorfoz.facade;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.block.data.type.Light;
import org.bukkit.entity.Player;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;
import java.util.UUID;

/**
 * Lumières montrées aux joueurs, sans rien écrire dans le monde : chaque joueur reçoit un faux bloc de lumière, et c'est
 * son jeu qui calcule l'éclairage. Le serveur n'a aucun calcul de lumière à faire, et rien ne reste si le plugin s'arrête.
 */
final class Lumieres {
    /** Par joueur : endroit et niveau de chaque lumière qu'il voit. */
    private final Map<UUID, Map<Location, Integer>> vues = new HashMap<>();

    static Light bloc(int niveau) {
        Light l = (Light) Material.LIGHT.createBlockData();
        l.setLevel(Math.max(0, Math.min(15, niveau)));
        return l;
    }

    /** Met à jour ce que voit le joueur : seules les différences partent. */
    void montrer(Player j, Map<Location, Integer> voulues, int portee, boolean tout) {
        Map<Location, Integer> v = vues.computeIfAbsent(j.getUniqueId(), k -> new HashMap<>());
        double p2 = (double) portee * portee;
        Location o = j.getLocation();
        for (Iterator<Map.Entry<Location, Integer>> it = v.entrySet().iterator(); it.hasNext(); ) {
            Location l = it.next().getKey();
            boolean ici = l.getWorld() == j.getWorld();
            if (ici && voulues.containsKey(l) && l.distanceSquared(o) <= p2) continue;
            if (ici) rendre(j, l);
            it.remove();
        }
        for (Map.Entry<Location, Integer> e : voulues.entrySet()) {
            Location l = e.getKey();
            if (l.getWorld() != j.getWorld() || l.distanceSquared(o) > p2) continue;
            if (!tout && e.getValue().equals(v.get(l))) continue;
            v.put(l, e.getValue());
            j.sendBlockChange(l, bloc(e.getValue()));
        }
    }

    /** Montre de nouveau le vrai bloc, sans charger de tronçon pour cela. */
    private static void rendre(Player j, Location l) {
        if (l.isChunkLoaded()) j.sendBlockChange(l, l.getBlock().getBlockData());
    }

    /** Le joueur vient de recevoir ce tronçon : ses lumières sont à lui renvoyer. */
    void oublier(UUID joueur, int cx, int cz) {
        Map<Location, Integer> v = vues.get(joueur);
        if (v != null) v.keySet().removeIf(l -> l.getBlockX() >> 4 == cx && l.getBlockZ() >> 4 == cz);
    }

    void oublier(UUID joueur) {
        vues.remove(joueur);
    }

    void eteindre() {
        for (Map.Entry<UUID, Map<Location, Integer>> e : vues.entrySet()) {
            Player j = Bukkit.getPlayer(e.getKey());
            if (j == null) continue;
            for (Location l : e.getValue().keySet())
                if (l.getWorld() == j.getWorld()) rendre(j, l);
        }
        vues.clear();
    }
}
