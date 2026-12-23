package fr.wozorfoz.ecrans;

import org.bukkit.Material;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.MapMeta;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Cartes déjà dessinées chez les joueurs, partagées par tous les écrans.
 * Redessiner une carte est ce qui coûte le plus cher au jeu : chaque tuile n'est donc envoyée qu'une fois,
 * et animer un écran revient à changer quelle carte est posée dans chaque cadre.
 */
final class Reserve {

    /** Une carte de la réserve. */
    static final class Case {
        final int rang;
        final int id;
        final ItemStack carte;
        Tuile contenu;
        int version;            // change quand la carte reçoit un autre contenu
        int usages;             // nombre de cadres qui la montrent en ce moment
        private Object paquet;

        @SuppressWarnings("deprecation")
        Case(int rang, int id) {
            this.rang = rang;
            this.id = id;
            carte = new ItemStack(Material.FILLED_MAP);
            MapMeta meta = (MapMeta) carte.getItemMeta();
            meta.setMapId(id);
            carte.setItemMeta(meta);
        }
    }

    private final Paquets paquets;
    private final int premierId;
    private final int taille;
    private final List<Case> cases = new ArrayList<>();
    /** De la moins à la plus récemment demandée. */
    private final LinkedHashMap<Tuile, Case> index = new LinkedHashMap<>(256, 0.75f, true);
    /** Par joueur : version reçue de chaque carte (0 : jamais). */
    private final Map<UUID, int[]> connues = new HashMap<>();

    Reserve(Paquets paquets, int premierId, int taille) {
        this.paquets = paquets;
        this.premierId = premierId;
        this.taille = taille;
    }

    boolean contient(Tuile t) {
        return index.containsKey(t);
    }

    int taille() {
        return cases.size();
    }

    /** Carte qui porte cette tuile ; au besoin, reprend la carte inutilisée depuis le plus longtemps. */
    Case prendre(Tuile t) {
        Case c = index.get(t);
        if (c == null) {
            if (cases.size() >= taille) {
                var it = index.entrySet().iterator();
                while (it.hasNext()) {
                    Case v = it.next().getValue();
                    if (v.usages > 0) continue;
                    it.remove();
                    c = v;
                    break;
                }
            }
            if (c == null) {    // réserve pas encore pleine, ou entièrement à l'écran
                c = new Case(cases.size(), premierId + cases.size());
                cases.add(c);
            }
            c.contenu = t;
            c.version++;
            c.paquet = null;
            index.put(t, c);
        }
        c.usages++;
        return c;
    }

    void rendre(Case c) {
        c.usages--;
    }

    /** Envoie la carte au joueur s'il ne l'a pas déjà ; vrai si elle est partie. */
    boolean envoyer(Player j, Case c) {
        int[] v = connues.get(j.getUniqueId());
        if (v == null || v.length <= c.rang) {
            v = v == null ? new int[Math.max(taille, c.rang + 1)] : java.util.Arrays.copyOf(v, c.rang + 256);
            connues.put(j.getUniqueId(), v);
        }
        if (v[c.rang] == c.version) return false;
        v[c.rang] = c.version;
        if (c.paquet == null) c.paquet = paquets.creer(c.id, new Patch(0, 0, 0, 128, 128, c.contenu.data));
        paquets.envoyer(j, c.paquet);
        return true;
    }

    void oublier(UUID joueur) {
        connues.remove(joueur);
    }
}
