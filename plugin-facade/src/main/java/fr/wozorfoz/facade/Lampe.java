package fr.wozorfoz.facade;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.block.data.BlockData;
import org.bukkit.entity.BlockDisplay;
import org.bukkit.entity.Display;

import java.util.Map;
import java.util.Set;

/**
 * Un vrai bloc lumineux (lanterne, lanterne aquatique) rendu réglable. Le bloc reste dans le monde ; les joueurs voient à
 * sa place une copie dont la luminosité change, et une lumière du niveau voulu.
 */
final class Lampe {
    static final Set<Material> SUSPENDUES = Set.of(Material.LANTERN, Material.SOUL_LANTERN);
    static final Set<Material> PLEINES = Set.of(Material.SEA_LANTERN, Material.GLOWSTONE, Material.SHROOMLIGHT);
    private static final BlockFace[] AUTOUR = {BlockFace.UP, BlockFace.WEST, BlockFace.EAST, BlockFace.NORTH, BlockFace.SOUTH, BlockFace.DOWN};

    final String groupe, monde;
    final int x, y, z;
    private BlockDisplay copie;
    private int lueur = -1;

    Lampe(String groupe, String monde, int x, int y, int z) {
        this.groupe = groupe;
        this.monde = monde;
        this.x = x;
        this.y = y;
        this.z = z;
    }

    void appliquer(Groupe g, Map<Location, BlockData> voulues) {
        World w = Bukkit.getWorld(monde);
        if (w == null || !w.isChunkLoaded(x >> 4, z >> 4)) return;
        Block b = w.getBlockAt(x, y, z);
        boolean pleine = PLEINES.contains(b.getType());
        if (!pleine && !SUSPENDUES.contains(b.getType())) {
            retirer();                              // bloc cassé ou remplacé : la lampe n'existe plus
            return;
        }
        if (copie == null || !copie.isValid()) {
            copie = w.spawn(new Location(w, x, y, z, 0, 0), BlockDisplay.class, d -> {
                d.setPersistent(false);
                d.addScoreboardTag(Spot.MARQUE);
                d.setBlock(b.getBlockData());
                d.setViewRange(2f);
            });
            lueur = -1;
        }
        int n = g.lumiere(15);
        if (n != lueur) {
            lueur = n;
            copie.setBrightness(new Display.Brightness(n, 15));
        }
        if (!pleine) {
            voulues.put(b.getLocation(), n > 0 ? Lumieres.bloc(n, false) : Material.AIR.createBlockData());
            return;
        }
        voulues.put(b.getLocation(), Material.BARRIER.createBlockData());
        if (n < 2) return;
        for (BlockFace f : AUTOUR) {
            Block c = b.getRelative(f);
            boolean eau = c.getType() == Material.WATER && c.getBlockData() instanceof org.bukkit.block.data.Levelled l && l.getLevel() == 0;
            if (!eau && !c.getType().isAir()) continue;
            voulues.put(c.getLocation(), Lumieres.bloc(n - 1, eau));
            return;
        }
    }

    void retirer() {
        if (copie != null) copie.remove();
        copie = null;
    }
}
