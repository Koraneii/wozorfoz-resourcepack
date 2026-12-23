package fr.wozorfoz.ecrans;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Rotation;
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
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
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
    private int tuilesParTick;

    /** Tuiles complètes à envoyer, joueur par joueur, un peu à chaque tick. */
    private record Envoi(Ecran ecran, int tuile) { }
    private final Map<UUID, Deque<Envoi>> files = new HashMap<>();
    private Reserve reserve;
    private int tuilesAnimees;
    private int neuves;            // cartes neuves déjà envoyées par les animations pendant ce tick
    private Tuile noir;

    Reserve reserve() {
        return reserve;
    }

    /** Une carte neuve est à dessiner par le jeu du joueur : trop d'un coup, et il saccade. Faux s'il faut attendre. */
    boolean reserver(Tuile[] image) {
        Set<Tuile> manquantes = new HashSet<>();
        for (Tuile t : image) if (!reserve.contient(t)) manquantes.add(t);
        int n = manquantes.size();
        if (n > 0 && neuves > 0 && neuves + n > tuilesAnimees) return false;
        neuves += n;
        return true;
    }

    /** Cadre de cet écran dans ce bloc, ou null si la zone n'est pas chargée ou le cadre absent. */
    ItemFrame trouverCadre(Ecran e, Block b) {
        World w = b.getWorld();
        if (!w.isChunkLoaded(b.getX() >> 4, b.getZ() >> 4)) return null;
        for (Entity en : w.getNearbyEntities(BoundingBox.of(b), en -> en instanceof ItemFrame)) {
            if (((ItemFrame) en).getFacing() == e.face
                    && e.nom.equals(en.getPersistentDataContainer().get(cleEcran, PersistentDataType.STRING))) return (ItemFrame) en;
        }
        return null;
    }

    @SuppressWarnings("deprecation")
    static ItemStack carte(int id) {
        ItemStack carte = new ItemStack(Material.FILLED_MAP);
        MapMeta meta = (MapMeta) carte.getItemMeta();
        meta.setMapId(id);
        carte.setItemMeta(meta);
        return carte;
    }

    @Override
    public void onDisable() {
        for (Ecran e : ecrans.values()) e.libererCadres();
    }

    /** Coins visés avec /ecran coin 1 et /ecran coin 2. */
    private record Coin(String monde, int x, int y, int z, BlockFace face, BlockFace regard) { }
    private final Map<UUID, Coin[]> coins = new HashMap<>();
    /** Visuels en cours de préparation à la demande. */
    private final Set<String> enPreparation = new HashSet<>();

    Paquets paquets() {
        return paquets;
    }

    @Override
    public void onEnable() {
        saveDefaultConfig();
        distance = Math.max(16, getConfig().getInt("distance-envoi", 128));
        idBase = getConfig().getInt("premier-id-carte", 1_900_000);
        tuilesParTick = Math.max(4, getConfig().getInt("tuiles-par-tick", 40));
        tuilesAnimees = Math.max(1, getConfig().getInt("tuiles-animees-par-tick", 140));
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
        noir = Tuile.unie(convertisseur.noir);
        chargerEcrans();
        int aLEcran = 0;
        for (Ecran e : ecrans.values()) aLEcran += e.tuiles();
        // loin des numéros propres aux écrans, qui se suivent à partir de premier-id-carte
        reserve = new Reserve(paquets, idBase + 100_000, Math.max(getConfig().getInt("cartes-en-reserve", 2048), aLEcran));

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

    // comptes à rebours en cours : écran -> instant de fin (ms), couleurs et titre
    private record Decompte(long fin, java.awt.Color fond, java.awt.Color encre, String titre) { }
    private final Map<String, Decompte> decomptes = new HashMap<>();
    private final Map<String, String> dernierDecompte = new HashMap<>();

    private void majDecomptes() {
        for (var en : new ArrayList<>(decomptes.entrySet())) {
            Ecran e = ecrans.get(en.getKey());
            if (e == null) { decomptes.remove(en.getKey()); continue; }
            Decompte d = en.getValue();
            long reste = Math.max(0, d.fin() - System.currentTimeMillis());
            long sec = (reste + 999) / 1000;
            String txt = (sec >= 3600 ? (sec / 3600) + ":" + String.format("%02d", (sec / 60) % 60) : String.valueOf(sec / 60))
                    + ":" + String.format("%02d", sec % 60);
            if (txt.equals(dernierDecompte.get(e.nom))) continue;
            dernierDecompte.put(e.nom, txt);
            String plein = d.titre().isEmpty() ? txt : d.titre() + "|" + txt;
            int c = e.colonnes, l = e.lignes;
            // dessin hors du fil principal, affichage au tick suivant
            Bukkit.getScheduler().runTaskAsynchronously(this, () -> {
                Visuel v = convertisseur.depuisImage("#decompte", Texte.dessiner(c * 128, l * 128, d.fond(), d.encre(), plein), c, l);
                Bukkit.getScheduler().runTask(this, () -> { if (decomptes.get(e.nom) == d) e.afficher(v, false, this); });
            });
            if (reste == 0) decomptes.remove(en.getKey());
        }
    }

    private java.awt.Color couleurTexte(CommandSender s, String n) {
        java.awt.Color c = Texte.COULEURS.get(n.toLowerCase(Locale.ROOT));
        if (c == null) s.sendMessage("§cCouleurs : " + String.join(", ", Texte.COULEURS.keySet()));
        return c;
    }

    private void tick() {
        tickCourant++;
        neuves = 0;
        if (tickCourant % 5 == 0 && !decomptes.isEmpty()) majDecomptes();
        for (Ecran e : ecrans.values()) e.tick(this);
        if (tickCourant % 20 == 0) {
            majSpectateurs();
            for (Ecran e : ecrans.values()) if (!e.spectateurs.isEmpty()) e.verifierCadres(this);
        }
        if (!files.isEmpty()) viderFiles();
    }

    private void demanderEnvoi(Player p, Ecran e) {
        if (e.cases == null) return;
        Deque<Envoi> f = files.computeIfAbsent(p.getUniqueId(), k -> new ArrayDeque<>());
        f.removeIf(v -> v.ecran() == e);
        for (int t = 0; t < e.tuiles(); t++) f.add(new Envoi(e, t));
    }

    private void viderFiles() {
        var it = files.entrySet().iterator();
        while (it.hasNext()) {
            var en = it.next();
            Player p = Bukkit.getPlayer(en.getKey());
            Deque<Envoi> f = en.getValue();
            for (int k = 0; p != null && k < tuilesParTick && !f.isEmpty(); ) {
                Envoi v = f.poll();
                Reserve.Case[] c = v.ecran().cases;
                if (c != null && reserve.envoyer(p, c[v.tuile()])) k++;
            }
            if (p == null || f.isEmpty()) it.remove();
        }
    }

    private void renvoyer(Ecran e) {
        for (UUID id : e.spectateurs) {
            Player p = Bukkit.getPlayer(id);
            if (p != null) demanderEnvoi(p, e);
        }
    }

    /** Une fois par seconde : qui est à portée de quel écran. */
    private void majSpectateurs() {
        for (Ecran e : ecrans.values()) {
            long portee = e.portee > 0 ? e.portee : distance;
            long d2 = portee * portee;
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
                    // seules les cartes qu'il n'a pas encore partiront
                    if (!e.spectateurs.contains(p.getUniqueId())) demanderEnvoi(p, e);
                }
            }
            for (UUID id : e.spectateurs) {
                Deque<Envoi> f = proches.contains(id) ? null : files.get(id);
                if (f != null) f.removeIf(v -> v.ecran() == e);
            }
            e.spectateurs = proches;
        }
    }

    private void oublier(Player p, long delai) {
        pretA.put(p.getUniqueId(), tickCourant + delai);
        files.remove(p.getUniqueId());
        reserve.oublier(p.getUniqueId());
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
        coins.remove(ev.getPlayer().getUniqueId());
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
        Set<String> affiches = new HashSet<>();
        for (Ecran e : ecrans.values()) {
            tailles.add(e.colonnes + "x" + e.lignes);
            if (e.memoire != null) affiches.add(Visuel.cle(e.memoire, e.colonnes, e.lignes));
        }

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
                    String nomVisuel = nomVisuel(f);
                    noms.add(nomVisuel);
                    double proportion = proportion(f);
                    for (String taille : tailles) {
                        String[] cr = taille.split("x");
                        int c = Integer.parseInt(cr[0]), r = Integer.parseInt(cr[1]);
                        // D'avance : les visuels aux proportions de l'écran, et ceux déjà affichés. Les autres à la demande.
                        boolean utile = proportion <= 0 || Math.abs(proportion * r / c - 1) < 0.05
                                || affiches.contains(Visuel.cle(nomVisuel, c, r));
                        if (!utile) continue;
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
                enPreparation.clear();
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

    private static String nomVisuel(File f) {
        return f.getName().substring(0, f.getName().lastIndexOf('.')).toLowerCase(Locale.ROOT);
    }

    /** Largeur / hauteur de l'image, lue dans l'en-tête ; 0 si inconnue. */
    private static double proportion(File f) {
        try (var flux = javax.imageio.ImageIO.createImageInputStream(f)) {
            var lecteurs = javax.imageio.ImageIO.getImageReaders(flux);
            if (!lecteurs.hasNext()) return 0;
            var lecteur = lecteurs.next();
            try {
                lecteur.setInput(flux);
                return (double) lecteur.getWidth(0) / lecteur.getHeight(0);
            } finally {
                lecteur.dispose();
            }
        } catch (IOException | RuntimeException ex) {
            return 0;
        }
    }

    /** Prépare un visuel qui n'a pas les proportions de l'écran, puis l'affiche si l'écran le demande toujours. */
    private void preparerPuisAfficher(CommandSender s, Ecran e, String nom, boolean boucle) {
        String cle = Visuel.cle(nom, e.colonnes, e.lignes);
        File[] fichiers = dossierVisuels.listFiles();
        File trouve = null;
        if (fichiers != null) {
            for (File f : fichiers) if (f.getName().lastIndexOf('.') > 0 && nomVisuel(f).equals(nom)) trouve = f;
        }
        if (trouve == null || !nomsVisuels.contains(nom)) {
            s.sendMessage("§cVisuel « " + nom + " » introuvable dans plugins/WzEcrans/visuels.");
            return;
        }
        s.sendMessage("§eVisuel « " + nom + " » en préparation pour cet écran (proportions différentes)…");
        if (!enPreparation.add(cle)) return;
        File f = trouve;
        int c = e.colonnes, r = e.lignes;
        getServer().getScheduler().runTaskAsynchronously(this, () -> {
            Visuel v = null;
            try {
                v = convertisseur.preparer(f, c, r, new ArrayList<>());
            } catch (IOException | RuntimeException ex) {
                getLogger().warning("Visuel " + f.getName() + " illisible : " + ex.getMessage());
            }
            Visuel pret = v;
            getServer().getScheduler().runTask(this, () -> {
                enPreparation.remove(cle);
                if (pret == null) return;
                Map<String, Visuel> m = new HashMap<>(visuels);
                m.put(cle, pret);
                visuels = m;
                for (Ecran x : ecrans.values()) {
                    if (x.colonnes == c && x.lignes == r && nom.equals(x.memoire)) x.afficher(pret, x.memoireBoucle, this);
                }
            });
        });
    }

    /** Remet sur chaque écran encore vide ce qu'il affichait avant l'arrêt du serveur. */
    private void restaurer() {
        int n = 0;
        for (Ecran e : ecrans.values()) {
            if (e.cases != null || e.memoire == null) continue;
            if (e.memoire.equals("#noir")) {
                e.remplir(noir, this);
                n++;
                continue;
            }
            Visuel v = visuels.get(Visuel.cle(e.memoire, e.colonnes, e.lignes));
            if (v == null) {
                getLogger().warning("Écran « " + e.nom + " » : visuel « " + e.memoire + " » introuvable, écran mis au noir");
                e.remplir(noir, this);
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
                        BlockFace.valueOf(s.getString("face")),
                        s.contains("haut") ? BlockFace.valueOf(s.getString("haut")) : null, s.getBoolean("mat", false),
                        s.getInt("colonnes"), s.getInt("lignes"), s.getInt("premier-id"));
                e.portee = s.getInt("portee", 0);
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
            if (e.face.getModY() != 0) s.set("haut", e.haut.name());
            if (e.mat) s.set("mat", true);
            if (e.portee > 0) s.set("portee", e.portee);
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
    // ---------------------------------------------------------------- déplacement de la scène (WzScene)

    private final Set<String> ecransADeplacer = new HashSet<>();

    /**
     * Appelé par WzScene. Les cadres ne peuvent pas être téléportés : « scene-preparer » les retire,
     * « scene-deplacer » recale l'écran (position et orientation) et les repose avec le même contenu.
     */
    private void sceneDeplacement(CommandSender s, String[] a) {
        Transfo t = Transfo.lire(a, 1);
        if (t == null) {
            s.sendMessage("§cArguments de déplacement invalides.");
            return;
        }
        if (a[0].equalsIgnoreCase("scene-preparer")) {
            ecransADeplacer.clear();
            for (Ecran e : ecrans.values()) {
                if (!t.dansBloc(e.monde, e.x, e.y, e.z)) continue;
                World w = Bukkit.getWorld(e.monde);
                if (w == null) continue;
                for (int k = 0; k < e.tuiles(); k++) retirerCadres(w, e.blocCadre(w, k), e.nom);
                ecransADeplacer.add(e.nom);
            }
            s.sendMessage("§7WzEcrans : cadres retirés pour " + ecransADeplacer.size() + " écran(s).");
            return;
        }
        int n = 0;
        for (String nom : ecransADeplacer) {
            Ecran e = ecrans.get(nom);
            World w = e == null ? null : Bukkit.getWorld(e.monde);
            if (w == null) continue;
            int[] b = t.bloc(e.x, e.y, e.z);
            Ecran ne = new Ecran(e.nom, e.monde, b[0], b[1], b[2], t.face(e.face), t.face(e.haut), e.mat, e.colonnes, e.lignes, e.premierId);
            ne.reprendre(e);
            ecrans.put(nom, ne);
            poser(ne, w);
            ne.verifierCadres(this);
            n++;
        }
        ecransADeplacer.clear();
        sauverEcrans();
        s.sendMessage("§7WzEcrans : " + n + " écran(s) recalé(s) et reposé(s).");
    }

    private int poser(Ecran e, World w) {
        int poses = 0;
        Rotation rotation = Rotation.values()[e.quartsCarte()]; // pour une carte, un cran = un quart de tour
        Class<? extends ItemFrame> type = e.mat ? ItemFrame.class : GlowItemFrame.class;
        for (int t = 0; t < e.tuiles(); t++) {
            Block b = e.blocCadre(w, t);
            retirerCadres(w, b, null, e.face); // un cadre du mur voisin peut occuper le même bloc : on n'y touche pas
            ItemStack carte = carte(e.premierId + t);
            Location l = b.getLocation();
            w.spawn(l, type, cadre -> {
                cadre.setFacingDirection(e.face, true);
                cadre.setItem(carte, false);
                cadre.setRotation(rotation);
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
        return retirerCadres(w, b, nom, null);
    }

    private int retirerCadres(World w, Block b, String nom, BlockFace face) {
        int n = 0;
        BoundingBox boite = BoundingBox.of(b);
        for (Entity en : w.getNearbyEntities(boite, en -> en instanceof ItemFrame)) {
            if (nom != null && !nom.equals(en.getPersistentDataContainer().get(cleEcran, PersistentDataType.STRING))) {
                continue;
            }
            if (face != null && ((ItemFrame) en).getFacing() != face) continue;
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
        if (a[0].equalsIgnoreCase("scene-preparer") || a[0].equalsIgnoreCase("scene-deplacer")) {
            sceneDeplacement(s, a);
            return true;
        }
        switch (a[0].toLowerCase(Locale.ROOT)) {
            case "definir" -> definir(s, a);
            case "coin" -> coin(s, a);
            case "portee" -> {
                Ecran e = ecran(s, a, 1);
                if (e == null) return true;
                try {
                    e.portee = Math.max(0, Integer.parseInt(a[2]));
                } catch (RuntimeException ex) {
                    s.sendMessage("§c/ecran portee <écran> <blocs> §7(0 : valeur de config.yml, " + distance + ")");
                    return true;
                }
                sauverEcrans();
                s.sendMessage("§a« " + e.nom + " » visible à " + (e.portee > 0 ? e.portee : distance) + " blocs de son centre.");
            }
            case "poser" -> {
                Ecran e = ecran(s, a, 1);
                if (e == null) return true;
                World w = Bukkit.getWorld(e.monde);
                if (w == null) {
                    s.sendMessage("§cMonde « " + e.monde + " » introuvable.");
                    return true;
                }
                int n = poser(e, w);
                e.verifierCadres(this);
                renvoyer(e);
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
                e.rendreCartes(this);
                ecrans.remove(e.nom);
                sauverEcrans();
                s.sendMessage("§aÉcran « " + e.nom + " » supprimé (les cadres restent : /ecran retirer avant).");
            }
            case "afficher" -> { if (a.length > 1) decomptes.remove(a[1]); afficher(s, a); }
            case "texte" -> {
                // /ecran texte <écran> <fond> <encre> <texte… avec | pour aller à la ligne>
                Ecran e = ecran(s, a, 1);
                if (e == null) return true;
                if (a.length < 5) { s.sendMessage("§c/ecran texte <écran> <fond> <encre> <texte, | pour changer de ligne>"); return true; }
                java.awt.Color f = couleurTexte(s, a[2]), c = couleurTexte(s, a[3]);
                if (f == null || c == null) return true;
                String t = String.join(" ", java.util.Arrays.copyOfRange(a, 4, a.length));
                decomptes.remove(e.nom);
                int col = e.colonnes, lig = e.lignes;
                Bukkit.getScheduler().runTaskAsynchronously(this, () -> {
                    Visuel v = convertisseur.depuisImage("#texte", Texte.dessiner(col * 128, lig * 128, f, c, t), col, lig);
                    Bukkit.getScheduler().runTask(this, () -> e.afficher(v, false, this));
                });
            }
            case "decompte" -> {
                // /ecran decompte <écran> <m:ss> [fond] [encre] [titre…]
                Ecran e = ecran(s, a, 1);
                if (e == null) return true;
                if (a.length < 3) { s.sendMessage("§c/ecran decompte <écran> <m:ss> [fond] [encre] [titre…] §7| §e/ecran decompte <écran> stop"); return true; }
                if (a[2].equalsIgnoreCase("stop")) { decomptes.remove(e.nom); return true; }
                long ms;
                try {
                    String[] p = a[2].split(":");
                    long sec = 0;
                    for (String x : p) sec = sec * 60 + Long.parseLong(x.trim());
                    ms = sec * 1000;
                } catch (NumberFormatException ex) { s.sendMessage("§cDurée attendue en m:ss, par exemple 5:00"); return true; }
                java.awt.Color f = a.length > 3 ? couleurTexte(s, a[3]) : Texte.COULEURS.get("noir");
                java.awt.Color c = a.length > 4 ? couleurTexte(s, a[4]) : Texte.COULEURS.get("blanc");
                if (f == null || c == null) return true;
                String titre = a.length > 5 ? String.join(" ", java.util.Arrays.copyOfRange(a, 5, a.length)) : "";
                dernierDecompte.remove(e.nom);
                decomptes.put(e.nom, new Decompte(System.currentTimeMillis() + ms, f, c, titre));
                e.lecture = false;
            }
            case "noir" -> {
                Ecran e = ecran(s, a, 1);
                if (e != null) {
                    decomptes.remove(e.nom);
                    e.remplir(noir, this);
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
        s.sendMessage("§e/ecran definir <nom> <largeur> <hauteur> [mat] §7: en visant le coin haut-gauche (mur, sol ou plafond)");
        s.sendMessage("§e/ecran coin 1 §7| §e/ecran coin 2 §7puis §e/ecran definir <nom> [mat] §7: surface entre deux coins opposés");
        s.sendMessage("§e/ecran portee <nom> <blocs> §7: distance à laquelle l'écran est envoyé");
        s.sendMessage("§e/ecran poser <nom> §7| §e/ecran retirer <nom> §7| §e/ecran supprimer <nom>");
        s.sendMessage("§e/ecran afficher <nom> <visuel> [boucle|unefois]");
        s.sendMessage("§e/ecran noir <nom> §7| §e/ecran stop <nom> §7| §e/ecran liste §7| §e/ecran recharger");
        s.sendMessage("§e/ecran texte <nom> <fond> <encre> <texte, | = ligne> §7| §e/ecran decompte <nom> <m:ss> [fond] [encre] [titre]");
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

    /** Point cardinal vers lequel le joueur regarde. */
    private static BlockFace regard(Player p) {
        return switch (Math.floorMod(Math.round(p.getLocation().getYaw() / 90f), 4)) {
            case 0 -> BlockFace.SOUTH;
            case 1 -> BlockFace.WEST;
            case 2 -> BlockFace.NORTH;
            default -> BlockFace.EAST;
        };
    }

    /**
     * Haut de l'image : vers le ciel sur un mur ; devant soi au sol (l'image se lit en avançant) ;
     * derrière soi au plafond, car c'est le haut de la vue quand on lève la tête.
     */
    private static BlockFace haut(BlockFace face, BlockFace regard) {
        return face == BlockFace.UP ? regard : face == BlockFace.DOWN ? regard.getOppositeFace() : BlockFace.UP;
    }

    private Coin viser(Player p) {
        Block cible = p.getTargetBlockExact(32);
        BlockFace face = p.getTargetBlockFace(32);
        if (cible == null || face == null || !face.isCartesian()) {
            p.sendMessage("§cVise la face d'un bloc : mur, sol ou plafond (32 blocs au maximum).");
            return null;
        }
        return new Coin(p.getWorld().getName(), cible.getX(), cible.getY(), cible.getZ(), face, regard(p));
    }

    private void coin(CommandSender s, String[] a) {
        if (!(s instanceof Player p)) {
            s.sendMessage("§cÀ faire en jeu, en visant le coin.");
            return;
        }
        if (a.length < 2 || !(a[1].equals("1") || a[1].equals("2"))) {
            s.sendMessage("§c/ecran coin <1|2> §7en visant deux coins opposés de la surface");
            return;
        }
        Coin c = viser(p);
        if (c == null) return;
        Coin[] deux = coins.computeIfAbsent(p.getUniqueId(), k -> new Coin[2]);
        deux[a[1].equals("1") ? 0 : 1] = c;
        s.sendMessage("§aCoin " + a[1] + " : " + c.x() + " " + c.y() + " " + c.z() + ", face " + c.face()
                + (deux[0] != null && deux[1] != null ? "§7. Ensuite : /ecran definir <nom> [mat]" : ""));
    }

    private void definir(CommandSender s, String[] a) {
        if (!(s instanceof Player p)) {
            s.sendMessage("§cÀ faire en jeu, en visant la surface.");
            return;
        }
        boolean mat = a.length > 2 && a[a.length - 1].equalsIgnoreCase("mat");
        int n = a.length - (mat ? 1 : 0);
        if (n != 2 && n != 4) {
            s.sendMessage("§c/ecran definir <nom> <largeur> <hauteur> [mat] §7ou, après deux coins, §c/ecran definir <nom> [mat]");
            return;
        }
        Coin c1;
        BlockFace haut;
        int x, y, z, c, r;
        if (n == 2) {
            Coin[] deux = coins.get(p.getUniqueId());
            if (deux == null || deux[0] == null || deux[1] == null) {
                s.sendMessage("§cVise d'abord deux coins opposés : /ecran coin 1, puis /ecran coin 2.");
                return;
            }
            c1 = deux[0];
            Coin c2 = deux[1];
            BlockFace f = c1.face();
            int ecart = (c2.x() - c1.x()) * f.getModX() + (c2.y() - c1.y()) * f.getModY() + (c2.z() - c1.z()) * f.getModZ();
            if (!c1.monde().equals(c2.monde()) || f != c2.face() || ecart != 0) {
                s.sendMessage("§cLes deux coins doivent être sur la même surface plate, du même côté.");
                return;
            }
            haut = haut(f, regard(p)); // sens de lecture : le regard au moment de définir
            BlockFace d = Ecran.droite(f, haut), b = haut.getOppositeFace();
            int ed = (c2.x() - c1.x()) * d.getModX() + (c2.z() - c1.z()) * d.getModZ();
            int eb = (c2.x() - c1.x()) * b.getModX() + (c2.y() - c1.y()) * b.getModY() + (c2.z() - c1.z()) * b.getModZ();
            int rd = Math.min(0, ed), rb = Math.min(0, eb); // recul du coin 1 jusqu'au coin en haut à gauche
            x = c1.x() + rd * d.getModX() + rb * b.getModX();
            y = c1.y() + rb * b.getModY();
            z = c1.z() + rd * d.getModZ() + rb * b.getModZ();
            c = Math.abs(ed) + 1;
            r = Math.abs(eb) + 1;
        } else {
            try {
                c = Integer.parseInt(a[2]);
                r = Integer.parseInt(a[3]);
            } catch (NumberFormatException ex) {
                s.sendMessage("§cLargeur et hauteur en nombre de blocs.");
                return;
            }
            c1 = viser(p);
            if (c1 == null) return;
            haut = haut(c1.face(), c1.regard());
            x = c1.x();
            y = c1.y();
            z = c1.z();
        }
        if (c < 1 || r < 1 || (long) c * r > 1024) {
            s.sendMessage("§cTaille invalide : " + c + " x " + r + " (1024 cartes au maximum). Coupe la surface en plusieurs écrans.");
            return;
        }
        Ecran ancien = ecrans.get(a[1]);
        if (ancien != null) {
            World w = Bukkit.getWorld(ancien.monde);
            if (w != null) for (int t = 0; t < ancien.tuiles(); t++) retirerCadres(w, ancien.blocCadre(w, t), ancien.nom);
            files.values().forEach(f -> f.removeIf(v -> v.ecran() == ancien));
            ancien.rendreCartes(this);
        }
        int id = ancien != null && ancien.tuiles() >= c * r ? ancien.premierId : prochainId();
        Ecran e = new Ecran(a[1], c1.monde(), x, y, z, c1.face(), haut, mat, c, r, id);
        // sol ou plafond : vu de la salle seulement ; un mur garde la portée générale
        if (c1.face().getModY() != 0) e.portee = Math.min(distance, (int) Math.ceil(Math.hypot(c, r) / 2) + 24);
        ecrans.put(e.nom, e);
        sauverEcrans();
        s.sendMessage("§aÉcran « " + e.nom + " » défini (" + e.type() + (mat ? ", mat" : "") + ") : " + c + " x " + r
                + " cartes, image idéale " + c * 128 + " x " + r * 128 + " pixels"
                + (c1.face().getModY() != 0 ? ", haut de l'image vers " + haut : "") + ". Ensuite : /ecran poser " + e.nom);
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
        boolean boucle = a.length < 4 || !a[3].equalsIgnoreCase("unefois");
        if (v == null) {
            if (chargement.get()) {
                s.sendMessage("§eLes visuels sont en cours de préparation, réessaie dans un instant.");
                return;
            }
            String nom = a[2].toLowerCase(Locale.ROOT);
            if (nomsVisuels.contains(nom)) {
                e.memoire = nom;
                e.memoireBoucle = boucle;
                sauverEcrans();
            }
            preparerPuisAfficher(s, e, nom, boucle);
            return;
        }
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
                    + " " + e.z + ", " + e.type() + " " + e.face + ") — " + (e.visuel == null ? "—" : e.visuel.nom
                    + (e.lecture ? " ▶" : "")) + " — " + e.spectateurs.size() + " spectateur(s)");
        }
        s.sendMessage("§7Cartes prêtes : " + reserve.taille());
        s.sendMessage("§6Visuels : §f" + String.join(", ", nomsVisuels));
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> choix = new ArrayList<>();
        if (a.length == 1) {
            choix.addAll(List.of("definir", "coin", "portee", "poser", "retirer", "supprimer", "afficher", "texte", "decompte", "noir", "stop", "liste",
                    "recharger"));
        } else if (a.length == 2 && a[0].equalsIgnoreCase("coin")) {
            choix.addAll(List.of("1", "2"));
        } else if (a[0].equalsIgnoreCase("definir") && (a.length == 3 || a.length == 5)) {
            choix.add("mat");
        } else if (a.length == 2 && !a[0].equalsIgnoreCase("liste") && !a[0].equalsIgnoreCase("recharger")) {
            choix.addAll(ecrans.keySet());
        } else if (a.length == 3 && a[0].equalsIgnoreCase("afficher")) {
            choix.addAll(nomsVisuels);
        } else if (a.length == 4 && a[0].equalsIgnoreCase("afficher")) {
            choix.addAll(List.of("boucle", "unefois"));
        } else if ((a[0].equalsIgnoreCase("texte") && (a.length == 3 || a.length == 4))
                || (a[0].equalsIgnoreCase("decompte") && (a.length == 4 || a.length == 5))) {
            choix.addAll(Texte.COULEURS.keySet());
        } else if (a.length == 3 && a[0].equalsIgnoreCase("decompte")) {
            choix.addAll(List.of("5:00", "1:00", "0:10", "stop"));
        }
        String debut = a[a.length - 1].toLowerCase(Locale.ROOT);
        choix.removeIf(c -> !c.toLowerCase(Locale.ROOT).startsWith(debut));
        return choix;
    }
}
