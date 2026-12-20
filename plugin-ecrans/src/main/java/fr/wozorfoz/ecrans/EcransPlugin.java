package fr.wozorfoz.ecrans;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabExecutor;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Entity;
import org.bukkit.entity.GlowItemFrame;
import org.bukkit.entity.ItemFrame;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerChangedWorldEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.player.PlayerRespawnEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.MapMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.BoundingBox;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.logging.Level;

public final class EcransPlugin extends JavaPlugin implements Listener, TabExecutor {

    private final Map<String, Ecran> ecrans = new LinkedHashMap<>();
    private volatile Map<String, Visuel> visuels = new HashMap<>();
    private volatile Set<String> nomsVisuels = new TreeSet<>();
    private final Map<UUID, Long> pretA = new HashMap<>();
    private final AtomicBoolean chargement = new AtomicBoolean();

    private Paquets paquets;
    private Convertisseur convertisseur;
    private NamespacedKey cleEcran;
    private File dossierVisuels;
    private File fichierEcrans;
    private long tickCourant;
    private int distance;
    private int idBase;

    Paquets paquets() {
        return paquets;
    }

    @Override
    public void onEnable() {
        saveDefaultConfig();
        distance = Math.max(16, getConfig().getInt("distance-envoi", 128));
        idBase = getConfig().getInt("premier-id-carte", 1_900_000);
        cleEcran = new NamespacedKey(this, "ecran");
        dossierVisuels = new File(getDataFolder(), "visuels");
        if (!dossierVisuels.isDirectory() && !dossierVisuels.mkdirs()) {
            getLogger().warning("Impossible de créer le dossier " + dossierVisuels);
        }
        fichierEcrans = new File(getDataFolder(), "ecrans.yml");

        try {
            paquets = new Paquets();
        } catch (ReflectiveOperationException | RuntimeException e) {
            getLogger().log(Level.SEVERE, "Version du serveur non prise en charge (paquets de carte)", e);
            getServer().getPluginManager().disablePlugin(this);
            return;
        }
        convertisseur = new Convertisseur();
        chargerEcrans();

        getServer().getPluginManager().registerEvents(this, this);
        var commande = getCommand("ecran");
        if (commande != null) {
            commande.setExecutor(this);
            commande.setTabCompleter(this);
        }
        getServer().getScheduler().runTaskTimer(this, this::tick, 1L, 1L);
        chargerVisuels(null);
    }

    // ---------------------------------------------------------------- boucle

    private void tick() {
        tickCourant++;
        for (Ecran e : ecrans.values()) e.tick(this);
        if (tickCourant % 20 == 0) majSpectateurs();
    }

    /** Une fois par seconde : qui est à portée de quel écran. */
    private void majSpectateurs() {
        long d2 = (long) distance * distance;
        for (Ecran e : ecrans.values()) {
            World w = Bukkit.getWorld(e.monde);
            if (w == null) {
                e.spectateurs = new HashSet<>();
                continue;
            }
            Location centre = e.centre(w);
            Set<UUID> proches = new HashSet<>();
            for (Player p : w.getPlayers()) {
                if (pretA.getOrDefault(p.getUniqueId(), 0L) > tickCourant) continue;
                if (p.getLocation().distanceSquared(centre) <= d2) {
                    proches.add(p.getUniqueId());
                    if (!e.spectateurs.contains(p.getUniqueId())) e.envoyerTout(p, this);
                }
            }
            e.spectateurs = proches;
        }
    }

    private void oublier(Player p, long delai) {
        pretA.put(p.getUniqueId(), tickCourant + delai);
        for (Ecran e : ecrans.values()) e.spectateurs.remove(p.getUniqueId());
    }

    @EventHandler
    public void arrivee(PlayerJoinEvent ev) {
        oublier(ev.getPlayer(), 40);
    }

    @EventHandler
    public void depart(PlayerQuitEvent ev) {
        oublier(ev.getPlayer(), 0);
        pretA.remove(ev.getPlayer().getUniqueId());
    }

    @EventHandler
    public void changementMonde(PlayerChangedWorldEvent ev) {
        oublier(ev.getPlayer(), 20);
    }

    @EventHandler
    public void reapparition(PlayerRespawnEvent ev) {
        oublier(ev.getPlayer(), 20);
    }

    // ---------------------------------------------------------------- visuels

    private void chargerVisuels(CommandSender demandeur) {
        if (!chargement.compareAndSet(false, true)) {
            if (demandeur != null) demandeur.sendMessage("§eUn chargement est déjà en cours.");
            return;
        }
        Set<String> tailles = new HashSet<>();
        for (Ecran e : ecrans.values()) tailles.add(e.colonnes + "x" + e.lignes);

        getServer().getScheduler().runTaskAsynchronously(this, () -> {
            long debut = System.currentTimeMillis();
            Map<String, Visuel> prets = new HashMap<>();
            Set<String> noms = new TreeSet<>();
            List<String> avertissements = new ArrayList<>();
            int erreurs = 0;
            long poids = 0;
            File[] fichiers = dossierVisuels.listFiles();
            if (fichiers != null) {
                for (File f : fichiers) {
                    String n = f.getName().toLowerCase(Locale.ROOT);
                    if (!(n.endsWith(".png") || n.endsWith(".gif") || n.endsWith(".jpg") || n.endsWith(".jpeg"))) {
                        continue;
                    }
                    noms.add(f.getName().substring(0, f.getName().lastIndexOf('.')).toLowerCase(Locale.ROOT));
                    for (String taille : tailles) {
                        String[] cr = taille.split("x");
                        int c = Integer.parseInt(cr[0]), r = Integer.parseInt(cr[1]);
                        try {
                            Visuel v = convertisseur.preparer(f, c, r, avertissements);
                            prets.put(Visuel.cle(v.nom, c, r), v);
                            poids += v.poids();
                        } catch (IOException | RuntimeException ex) {
                            erreurs++;
                            getLogger().warning("Visuel " + f.getName() + " illisible : " + ex.getMessage());
                        }
                    }
                }
            }
            long duree = System.currentTimeMillis() - debut;
            int total = prets.size();
            int nbErreurs = erreurs;
            long mo = poids / (1024 * 1024);
            getServer().getScheduler().runTask(this, () -> {
                visuels = prets;
                nomsVisuels = noms;
                chargement.set(false);
                for (String a : avertissements) getLogger().warning(a);
                String bilan = noms.size() + " visuel(s), " + total + " version(s) prête(s) en "
                        + duree + " ms, environ " + mo + " Mo en mémoire"
                        + (nbErreurs > 0 ? ", " + nbErreurs + " erreur(s) (voir la console)" : "");
                getLogger().info(bilan);
                if (demandeur != null) demandeur.sendMessage("§a" + bilan);
                restaurer();
            });
        });
    }

    /** Remet sur chaque écran encore vide ce qu'il affichait avant l'arrêt du serveur. */
    private void restaurer() {
        int n = 0;
        for (Ecran e : ecrans.values()) {
            if (e.toile != null || e.memoire == null) continue;
            if (e.memoire.equals("#noir")) {
                e.remplir(convertisseur.noir, this);
                n++;
                continue;
            }
            Visuel v = visuels.get(Visuel.cle(e.memoire, e.colonnes, e.lignes));
            if (v == null) {
                getLogger().warning("Écran « " + e.nom + " » : visuel « " + e.memoire + " » introuvable, écran laissé vide");
                continue;
            }
            e.afficher(v, e.memoireBoucle, this);
            n++;
        }
        if (n > 0) getLogger().info(n + " écran(s) remis dans leur dernier état");
    }

    // ---------------------------------------------------------------- écrans

    private void chargerEcrans() {
        ecrans.clear();
        if (!fichierEcrans.exists()) return;
        YamlConfiguration y = YamlConfiguration.loadConfiguration(fichierEcrans);
        for (String nom : y.getKeys(false)) {
            ConfigurationSection s = y.getConfigurationSection(nom);
            if (s == null) continue;
            try {
                Ecran e = new Ecran(nom, s.getString("monde"), s.getInt("x"), s.getInt("y"), s.getInt("z"),
                        BlockFace.valueOf(s.getString("face")), s.getInt("colonnes"), s.getInt("lignes"),
                        s.getInt("premier-id"));
                e.memoire = s.getString("affiche");
                e.memoireBoucle = s.getBoolean("boucle", true);
                ecrans.put(nom, e);
            } catch (RuntimeException ex) {
                getLogger().warning("Écran « " + nom + " » mal défini dans ecrans.yml : " + ex.getMessage());
            }
        }
    }

    private void sauverEcrans() {
        YamlConfiguration y = new YamlConfiguration();
        for (Ecran e : ecrans.values()) {
            ConfigurationSection s = y.createSection(e.nom);
            s.set("monde", e.monde);
            s.set("x", e.x);
            s.set("y", e.y);
            s.set("z", e.z);
            s.set("face", e.face.name());
            s.set("colonnes", e.colonnes);
            s.set("lignes", e.lignes);
            s.set("premier-id", e.premierId);
            if (e.memoire != null) {
                s.set("affiche", e.memoire);
                s.set("boucle", e.memoireBoucle);
            }
        }
        try {
            y.save(fichierEcrans);
        } catch (IOException ex) {
            getLogger().log(Level.WARNING, "Sauvegarde de ecrans.yml impossible", ex);
        }
    }

    private int prochainId() {
        int id = idBase;
        for (Ecran e : ecrans.values()) id = Math.max(id, e.premierId + e.tuiles());
        return id;
    }

    @SuppressWarnings("deprecation")
    private int poser(Ecran e, World w) {
        int poses = 0;
        for (int t = 0; t < e.tuiles(); t++) {
            Block b = e.blocCadre(w, t);
            retirerCadres(w, b, null);
            ItemStack carte = new ItemStack(Material.FILLED_MAP);
            MapMeta meta = (MapMeta) carte.getItemMeta();
            meta.setMapId(e.premierId + t);
            carte.setItemMeta(meta);
            Location l = b.getLocation();
            w.spawn(l, GlowItemFrame.class, cadre -> {
                cadre.setFacingDirection(e.face, true);
                cadre.setItem(carte, false);
                cadre.setVisible(false);
                cadre.setFixed(true);
                cadre.setInvulnerable(true);
                cadre.setPersistent(true);
                cadre.getPersistentDataContainer().set(cleEcran, PersistentDataType.STRING, e.nom);
            });
            poses++;
        }
        return poses;
    }

    /** Retire les cadres d'un bloc ; si nom est donné, seulement ceux de cet écran. */
    private int retirerCadres(World w, Block b, String nom) {
        int n = 0;
        BoundingBox boite = BoundingBox.of(b);
        for (Entity en : w.getNearbyEntities(boite, en -> en instanceof ItemFrame)) {
            if (nom != null && !nom.equals(en.getPersistentDataContainer().get(cleEcran, PersistentDataType.STRING))) {
                continue;
            }
            en.remove();
            n++;
        }
        return n;
    }

    // ---------------------------------------------------------------- commandes

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (a.length == 0) {
            aide(s);
            return true;
        }
        switch (a[0].toLowerCase(Locale.ROOT)) {
            case "definir" -> definir(s, a);
            case "poser" -> {
                Ecran e = ecran(s, a, 1);
                if (e == null) return true;
                World w = Bukkit.getWorld(e.monde);
                if (w == null) {
                    s.sendMessage("§cMonde « " + e.monde + " » introuvable.");
                    return true;
                }
                int n = poser(e, w);
                for (UUID id : e.spectateurs) {
                    Player p = Bukkit.getPlayer(id);
                    if (p != null) e.envoyerTout(p, this);
                }
                s.sendMessage("§a" + n + " cadres posés pour « " + e.nom + " ».");
            }
            case "retirer" -> {
                Ecran e = ecran(s, a, 1);
                if (e == null) return true;
                World w = Bukkit.getWorld(e.monde);
                int n = 0;
                if (w != null) for (int t = 0; t < e.tuiles(); t++) n += retirerCadres(w, e.blocCadre(w, t), e.nom);
                s.sendMessage("§a" + n + " cadres retirés pour « " + e.nom + " ».");
            }
            case "supprimer" -> {
                Ecran e = ecran(s, a, 1);
                if (e == null) return true;
                ecrans.remove(e.nom);
                sauverEcrans();
                s.sendMessage("§aÉcran « " + e.nom + " » supprimé (les cadres restent : /ecran retirer avant).");
            }
            case "afficher" -> afficher(s, a);
            case "noir" -> {
                Ecran e = ecran(s, a, 1);
                if (e != null) {
                    e.remplir(convertisseur.noir, this);
                    e.memoire = "#noir";
                    sauverEcrans();
                }
            }
            case "stop" -> {
                Ecran e = ecran(s, a, 1);
                if (e != null) e.lecture = false;
            }
            case "liste" -> liste(s);
            case "recharger" -> chargerVisuels(s);
            default -> aide(s);
        }
        return true;
    }

    private void aide(CommandSender s) {
        s.sendMessage("§6WzÉcrans §7— commandes :");
        s.sendMessage("§e/ecran definir <nom> <largeur> <hauteur> §7: en visant le mur, coin haut-gauche");
        s.sendMessage("§e/ecran poser <nom> §7| §e/ecran retirer <nom> §7| §e/ecran supprimer <nom>");
        s.sendMessage("§e/ecran afficher <nom> <visuel> [boucle|unefois]");
        s.sendMessage("§e/ecran noir <nom> §7| §e/ecran stop <nom> §7| §e/ecran liste §7| §e/ecran recharger");
    }

    private Ecran ecran(CommandSender s, String[] a, int i) {
        if (a.length <= i) {
            s.sendMessage("§cIl manque le nom de l'écran.");
            return null;
        }
        Ecran e = ecrans.get(a[i]);
        if (e == null) s.sendMessage("§cÉcran « " + a[i] + " » inconnu.");
        return e;
    }

    private void definir(CommandSender s, String[] a) {
        if (!(s instanceof Player p)) {
            s.sendMessage("§cÀ faire en jeu, en visant le mur.");
            return;
        }
        if (a.length < 4) {
            s.sendMessage("§c/ecran definir <nom> <largeur> <hauteur>");
            return;
        }
        int c, r;
        try {
            c = Integer.parseInt(a[2]);
            r = Integer.parseInt(a[3]);
        } catch (NumberFormatException ex) {
            s.sendMessage("§cLargeur et hauteur en nombre de blocs.");
            return;
        }
        if (c < 1 || r < 1 || c * r > 1024) {
            s.sendMessage("§cTaille invalide (1024 cartes au maximum).");
            return;
        }
        Block cible = p.getTargetBlockExact(16);
        BlockFace face = p.getTargetBlockFace(16);
        if (cible == null || face == null || face.getModY() != 0 || (face.getModX() != 0 && face.getModZ() != 0)) {
            s.sendMessage("§cVise la face d'un bloc de mur (pas un sol ni un plafond).");
            return;
        }
        Ecran ancien = ecrans.get(a[1]);
        int id = ancien != null && ancien.tuiles() >= c * r ? ancien.premierId : prochainId();
        Ecran e = new Ecran(a[1], p.getWorld().getName(), cible.getX(), cible.getY(), cible.getZ(), face, c, r, id);
        ecrans.put(e.nom, e);
        sauverEcrans();
        s.sendMessage("§aÉcran « " + e.nom + " » défini : " + c + " x " + r + " cartes, face " + face
                + ", vers la droite : " + e.droite() + ". Ensuite : /ecran poser " + e.nom);
        chargerVisuels(s);
    }

    private void afficher(CommandSender s, String[] a) {
        Ecran e = ecran(s, a, 1);
        if (e == null) return;
        if (a.length < 3) {
            s.sendMessage("§cIl manque le nom du visuel.");
            return;
        }
        Visuel v = visuels.get(Visuel.cle(a[2], e.colonnes, e.lignes));
        if (v == null) {
            s.sendMessage(chargement.get()
                    ? "§eLes visuels sont en cours de préparation, réessaie dans un instant."
                    : "§cVisuel « " + a[2] + " » introuvable dans plugins/WzEcrans/visuels.");
            return;
        }
        boolean boucle = a.length < 4 || !a[3].equalsIgnoreCase("unefois");
        e.afficher(v, boucle, this);
        if (!a[2].equalsIgnoreCase(e.memoire) || boucle != e.memoireBoucle) {
            e.memoire = a[2].toLowerCase(Locale.ROOT);
            e.memoireBoucle = boucle;
            sauverEcrans(); // seulement quand le contenu change : le Séquenceur peut appeler cette commande souvent
        }
    }

    private void liste(CommandSender s) {
        s.sendMessage("§6Écrans :");
        for (Ecran e : ecrans.values()) {
            s.sendMessage("§e" + e.nom + " §7" + e.colonnes + "x" + e.lignes + " (" + e.monde + " " + e.x + " " + e.y
                    + " " + e.z + ", face " + e.face + ") — " + (e.visuel == null ? "—" : e.visuel.nom
                    + (e.lecture ? " ▶" : "")) + " — " + e.spectateurs.size() + " spectateur(s)");
        }
        s.sendMessage("§6Visuels : §f" + String.join(", ", nomsVisuels));
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> choix = new ArrayList<>();
        if (a.length == 1) {
            choix.addAll(List.of("definir", "poser", "retirer", "supprimer", "afficher", "noir", "stop", "liste",
                    "recharger"));
        } else if (a.length == 2 && !a[0].equalsIgnoreCase("liste") && !a[0].equalsIgnoreCase("recharger")) {
            choix.addAll(ecrans.keySet());
        } else if (a.length == 3 && a[0].equalsIgnoreCase("afficher")) {
            choix.addAll(nomsVisuels);
        } else if (a.length == 4 && a[0].equalsIgnoreCase("afficher")) {
            choix.addAll(List.of("boucle", "unefois"));
        }
        String debut = a[a.length - 1].toLowerCase(Locale.ROOT);
        choix.removeIf(c -> !c.toLowerCase(Locale.ROOT).startsWith(debut));
        return choix;
    }
}
