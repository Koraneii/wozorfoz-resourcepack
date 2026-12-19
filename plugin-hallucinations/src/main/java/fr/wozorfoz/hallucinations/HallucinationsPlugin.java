package fr.wozorfoz.hallucinations;

import com.destroystokyo.paper.event.entity.EntityAddToWorldEvent;
import org.bukkit.Bukkit;
import org.bukkit.World;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.plugin.java.JavaPlugin;

/**
 * Hallucinations : toute entité portant le tag « wz_hallu » est cachée à tout le monde,
 * sauf aux joueurs qui portent le tag « wz_hallu_cible » au moment où elle apparaît.
 * Le datapack wz_nature pose le tag sur le joueur, fait apparaître l'entité, puis retire le tag.
 * Sans ce plugin, l'hallucination serait simplement visible de tous.
 */
public final class HallucinationsPlugin extends JavaPlugin implements Listener {

    static final String TAG_ENTITE = "wz_hallu";
    static final String TAG_CIBLE = "wz_hallu_cible";

    @Override
    public void onEnable() {
        getServer().getPluginManager().registerEvents(this, this);
        // entités déjà présentes (rechargement) : cachées à tous
        for (World w : Bukkit.getWorlds()) {
            for (Entity e : w.getEntities()) {
                if (e.getScoreboardTags().contains(TAG_ENTITE)) e.setVisibleByDefault(false);
            }
        }
        getLogger().info("Hallucinations prêtes : les entités « " + TAG_ENTITE + " » ne sont vues que de leur cible.");
    }

    @EventHandler(priority = EventPriority.MONITOR)
    public void onAdd(EntityAddToWorldEvent event) {
        Entity e = event.getEntity();
        if (!e.getScoreboardTags().contains(TAG_ENTITE)) return;
        e.setVisibleByDefault(false);
        for (Player p : Bukkit.getOnlinePlayers()) {
            if (p.getScoreboardTags().contains(TAG_CIBLE)) p.showEntity(this, e);
        }
    }

}
