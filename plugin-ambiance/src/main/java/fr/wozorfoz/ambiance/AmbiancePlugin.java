package fr.wozorfoz.ambiance;

import com.destroystokyo.paper.event.player.PlayerJumpEvent;
import net.kyori.adventure.bossbar.BossBar;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Bukkit;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Sound;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabExecutor;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerToggleSneakEvent;
import org.bukkit.plugin.java.JavaPlugin;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.logging.Level;

/** Jauge d'ambiance : le public la remplit en sautant ; pleine, elle déclenche une récompense. */
public final class AmbiancePlugin extends JavaPlugin implements TabExecutor, Listener {

    private boolean active;
    private double jauge;                 // 0 à 1
    private long tick, fin;
    private int palier = -1, teinte = -1;
    private int presents = 1;
    private BossBar barre;
    private final Set<UUID> spectateurs = new HashSet<>();
    private final Map<UUID, Long> dernier = new HashMap<>();
    private final Map<UUID, Double> points = new HashMap<>();

    @Override
    public void onEnable() {
        saveDefaultConfig();
        getServer().getPluginManager().registerEvents(this, this);
        var c = getCommand("ambiance");
        if (c != null) { c.setExecutor(this); c.setTabCompleter(this); }
        getServer().getScheduler().runTaskTimer(this, this::boucle, 1L, 1L);
    }

    @Override
    public void onDisable() {
        cacher();
    }

    private boolean dansFosse(Player p) {
        if (p.getGameMode() == GameMode.SPECTATOR) return false;
        var pub = Bukkit.getPluginManager().getPlugin("WzPublic");
        var z = pub == null ? null : pub.getConfig().getConfigurationSection("zone");
        if (z == null) return true;
        Location l = p.getLocation();
        return l.getWorld().getName().equals(z.getString("monde", l.getWorld().getName()))
                && entre(l.getX(), z.getDouble("x1"), z.getDouble("x2"), 0, 1)
                && entre(l.getY(), z.getDouble("y1"), z.getDouble("y2"), 2, 4)
                && entre(l.getZ(), z.getDouble("z1"), z.getDouble("z2"), 0, 1);
    }

    private static boolean entre(double v, double a, double b, double bas, double haut) {
        return v >= Math.min(a, b) - bas && v <= Math.max(a, b) + haut;
    }

    // ---------------------------------------------------------------- participation

    @EventHandler(ignoreCancelled = true)
    public void saut(PlayerJumpEvent e) {
        participer(e.getPlayer(), 1);
    }

    @EventHandler(ignoreCancelled = true)
    public void accroupi(PlayerToggleSneakEvent e) {
        if (e.isSneaking()) participer(e.getPlayer(), getConfig().getDouble("accroupi", 0.5));
    }

    private void participer(Player p, double valeur) {
        if (!active || valeur <= 0 || !spectateurs.contains(p.getUniqueId())) return;
        Long d = dernier.get(p.getUniqueId());
        if (d != null && tick - d < getConfig().getInt("intervalle-min", 6)) return;
        dernier.put(p.getUniqueId(), tick);
        points.merge(p.getUniqueId(), valeur, Double::sum);
        jauge = Math.min(1, jauge + valeur / (Math.max(1, getConfig().getDouble("sauts-par-joueur", 12)) * presents));
    }

    // ---------------------------------------------------------------- déroulement

    private void lancer(CommandSender s, int secondes) {
        if (active) arreter();
        active = true;
        jauge = 0;
        palier = teinte = -1;
        points.clear();
        dernier.clear();
        fin = tick + secondes * 20L;
        barre = BossBar.bossBar(Component.empty(), 0, BossBar.Color.BLUE, BossBar.Overlay.NOTCHED_10);
        compter();
        for (Player p : Bukkit.getOnlinePlayers()) if (spectateurs.contains(p.getUniqueId())) p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_PLING, 0.7f, 1.2f);
        s.sendMessage("§aJauge d'ambiance lancée : " + secondes + " s, " + spectateurs.size() + " joueur(s) dans la fosse.");
    }

    /** Présents dans la fosse, relevés deux fois par seconde. */
    private void compter() {
        for (Player p : Bukkit.getOnlinePlayers()) {
            boolean la = dansFosse(p);
            if (la && spectateurs.add(p.getUniqueId())) p.showBossBar(barre);
            else if (!la && spectateurs.remove(p.getUniqueId())) p.hideBossBar(barre);
        }
        spectateurs.removeIf(u -> Bukkit.getPlayer(u) == null);
        presents = Math.max(1, spectateurs.size());
    }

    private void cacher() {
        if (barre != null) for (Player p : Bukkit.getOnlinePlayers()) p.hideBossBar(barre);
        spectateurs.clear();
        barre = null;
    }

    private void arreter() {
        active = false;
        cacher();
    }

    private void boucle() {
        tick++;
        if (!active) return;
        if (tick % 10 == 0) compter();
        if (jauge >= 1) {
            meilleur();
            arreter();
            lancerCommandes("reussite");
            return;
        }
        if (tick >= fin) {
            arreter();
            lancerCommandes("echec");
            return;
        }
        jauge = Math.max(0, jauge - getConfig().getDouble("descente", 4) / 100 / 20);
        if (tick % 4 != 0) return;
        barre.progress((float) jauge);
        barre.name(Component.text(getConfig().getString("titre", "SAUTEZ !") + "  ", NamedTextColor.LIGHT_PURPLE, TextDecoration.BOLD)
                .append(Component.text(Math.round(jauge * 100) + " %   " + (fin - tick + 19) / 20 + " s", NamedTextColor.WHITE)));
        barre.color(jauge < 0.34 ? BossBar.Color.BLUE : jauge < 0.67 ? BossBar.Color.PURPLE : BossBar.Color.PINK);
        int p = (int) Math.floor(jauge * 10);
        // une marge évite que l'écran clignote entre deux paliers quand la jauge hésite
        if (p > palier || jauge * 10 < palier - 0.4) {
            palier = p;
            for (String e : getConfig().getStringList("ecrans"))
                commande(String.format("ecran afficher %s jauge-%02d boucle", e, p));
        }
        List<String> b = getConfig().getStringList("batons");
        if (!b.isEmpty()) {
            int t = Math.min(b.size() - 1, (int) (jauge * b.size()));
            if (t != teinte) {
                teinte = t;
                commande("public couleur " + b.get(t));
            }
        }
    }

    private void meilleur() {
        UUID u = points.entrySet().stream().max(Map.Entry.comparingByValue()).map(Map.Entry::getKey).orElse(null);
        Player m = u == null ? null : Bukkit.getPlayer(u);
        for (Player p : Bukkit.getOnlinePlayers()) {
            if (!spectateurs.contains(p.getUniqueId())) continue;
            p.playSound(p.getLocation(), Sound.UI_TOAST_CHALLENGE_COMPLETE, 0.8f, 1f);
            if (m != null && presents > 1) p.sendMessage(Component.text("Le plus déchaîné de la fosse : ", NamedTextColor.LIGHT_PURPLE)
                    .append(Component.text(m.getName(), NamedTextColor.WHITE, TextDecoration.BOLD)));
        }
    }

    private void lancerCommandes(String cle) {
        for (String c : getConfig().getStringList(cle)) commande(c);
    }

    private void commande(String c) {
        try {
            Bukkit.dispatchCommand(Bukkit.getConsoleSender(), c.startsWith("/") ? c.substring(1) : c);
        } catch (RuntimeException e) {
            getLogger().log(Level.WARNING, "Commande en erreur : " + c, e);
        }
    }

    // ---------------------------------------------------------------- commandes

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        switch (a.length == 0 ? "aide" : a[0].toLowerCase(Locale.ROOT)) {
            case "lancer" -> {
                int d = getConfig().getInt("duree", 30);
                try {
                    if (a.length > 1) d = Integer.parseInt(a[1]);
                } catch (NumberFormatException e) {
                    s.sendMessage("§c/ambiance lancer [secondes]");
                    return true;
                }
                lancer(s, Math.max(3, Math.min(600, d)));
            }
            case "stop" -> { boolean avant = active; arreter(); if (avant) lancerCommandes("echec"); s.sendMessage("§aJauge arrêtée."); }
            case "reload" -> { reloadConfig(); s.sendMessage("§aRéglages relus."); }
            case "info" -> s.sendMessage(active ? "§aJauge à " + Math.round(jauge * 100) + " %, " + presents + " présent(s), " + (fin - tick) / 20 + " s restantes."
                    : "§7Aucune jauge en cours.");
            default -> {
                s.sendMessage("§6WzAmbiance §7— le public remplit la jauge en sautant");
                s.sendMessage("§e/ambiance lancer [secondes] §8| §estop §8| §einfo §8| §ereload");
            }
        }
        return true;
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> c = new ArrayList<>(a.length == 1 ? List.of("lancer", "stop", "info", "reload") : List.of());
        c.removeIf(x -> !x.startsWith(a[a.length - 1].toLowerCase(Locale.ROOT)));
        return c;
    }
}
