package fr.wozorfoz.ecrans;

import org.bukkit.map.MapPalette;
import org.w3c.dom.NamedNodeMap;
import org.w3c.dom.Node;

import javax.imageio.ImageIO;
import javax.imageio.ImageReader;
import javax.imageio.metadata.IIOMetadata;
import javax.imageio.stream.ImageInputStream;
import java.awt.AlphaComposite;
import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;
import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;

/**
 * Transforme des PNG, JPG et GIF en données de cartes, une seule fois, au chargement.
 * Pendant le show, plus aucune conversion n'a lieu.
 */
final class Convertisseur {

    /** Table de correspondance couleur (5 bits par canal) vers couleur de carte. */
    private final byte[] table = new byte[32 * 32 * 32];
    final byte noir;

    @SuppressWarnings("deprecation")
    Convertisseur() {
        List<int[]> palette = new ArrayList<>();
        List<Byte> indices = new ArrayList<>();
        for (int i = 4; i < 256; i++) {
            Color c;
            try {
                c = MapPalette.getColor((byte) i);
            } catch (RuntimeException fin) {
                break;
            }
            if (c == null || c.getAlpha() < 255) continue;
            palette.add(new int[]{c.getRed(), c.getGreen(), c.getBlue()});
            indices.add((byte) i);
        }
        for (int r = 0; r < 32; r++) {
            for (int g = 0; g < 32; g++) {
                for (int b = 0; b < 32; b++) {
                    int rr = r * 8 + 4, gg = g * 8 + 4, bb = b * 8 + 4;
                    long meilleur = Long.MAX_VALUE;
                    byte choix = 0;
                    for (int k = 0; k < palette.size(); k++) {
                        int[] p = palette.get(k);
                        long dr = rr - p[0], dg = gg - p[1], db = bb - p[2];
                        long d = 2 * dr * dr + 4 * dg * dg + 3 * db * db;
                        if (d < meilleur) {
                            meilleur = d;
                            choix = indices.get(k);
                        }
                    }
                    table[(r << 10) | (g << 5) | b] = choix;
                }
            }
        }
        noir = table[0];
    }

    byte couleur(int argb) {
        if ((argb >>> 24) < 128) return 0; // transparent
        int r = (argb >> 19) & 31, g = (argb >> 11) & 31, b = (argb >> 3) & 31;
        return table[(r << 10) | (g << 5) | b];
    }

    /** Lit un fichier et le prépare pour un écran de colonnes x lignes cartes. */
    Visuel preparer(File fichier, int colonnes, int lignes, List<String> avertissements) throws IOException {
        int largeur = colonnes * 128, hauteur = lignes * 128;
        String nom = fichier.getName();
        String base = nom.substring(0, nom.lastIndexOf('.'));

        List<Patch[]> diffs = new ArrayList<>();
        List<Integer> delais = new ArrayList<>();
        byte[][][] etat = new byte[2][][]; // [0] = première image, [1] = image précédente
        boolean[] avertiTaille = {false};

        lireImages(fichier, (image, delaiCentiemes) -> {
            if (!avertiTaille[0] && (image.getWidth() != largeur || image.getHeight() != hauteur)) {
                avertiTaille[0] = true;
                avertissements.add(nom + " fait " + image.getWidth() + " x " + image.getHeight()
                        + " px, redimensionné en " + largeur + " x " + hauteur + " px");
            }
            byte[][] tuiles = decouper(convertir(mettreALaTaille(image, largeur, hauteur)), colonnes, lignes);
            if (etat[0] == null) {
                etat[0] = tuiles;
                diffs.add(null);
            } else {
                diffs.add(difference(etat[1], tuiles));
            }
            etat[1] = tuiles;
            int centiemes = delaiCentiemes <= 1 ? 10 : delaiCentiemes; // délai absent = 10 images/s
            delais.add(Math.max(1, Math.round(centiemes / 5f)));
        });

        if (etat[0] == null) throw new IOException("aucune image lisible");
        if (delais.size() > 1) diffs.set(0, difference(etat[1], etat[0]));

        int[] d = new int[delais.size()];
        for (int i = 0; i < d.length; i++) d[i] = delais.get(i);
        return new Visuel(base, colonnes, lignes, etat[0], diffs.toArray(new Patch[0][]), d);
    }

    /** Visuel d'une seule image, à partir d'une image déjà dessinée (texte, compte à rebours). */
    Visuel depuisImage(String nom, BufferedImage image, int colonnes, int lignes) {
        byte[][] tuiles = decouper(convertir(mettreALaTaille(image, colonnes * 128, lignes * 128)), colonnes, lignes);
        return new Visuel(nom, colonnes, lignes, tuiles, new Patch[][]{null}, new int[]{1});
    }

    private interface Recepteur {
        void image(BufferedImage image, int delaiCentiemes) throws IOException;
    }

    private void lireImages(File fichier, Recepteur recepteur) throws IOException {
        String nom = fichier.getName().toLowerCase(Locale.ROOT);
        if (!nom.endsWith(".gif")) {
            BufferedImage image = ImageIO.read(fichier);
            if (image == null) throw new IOException("format non reconnu");
            recepteur.image(image, 0);
            return;
        }
        Iterator<ImageReader> lecteurs = ImageIO.getImageReadersByFormatName("gif");
        if (!lecteurs.hasNext()) throw new IOException("lecteur GIF indisponible");
        ImageReader lecteur = lecteurs.next();
        try (ImageInputStream entree = ImageIO.createImageInputStream(fichier)) {
            lecteur.setInput(entree, false);
            int nombre = lecteur.getNumImages(true);
            int l = -1, h = -1;
            IIOMetadata flux = lecteur.getStreamMetadata();
            if (flux != null) {
                Node ecran = enfant(flux.getAsTree("javax_imageio_gif_stream_1.0"), "LogicalScreenDescriptor");
                if (ecran != null) {
                    l = entier(ecran, "logicalScreenWidth", -1);
                    h = entier(ecran, "logicalScreenHeight", -1);
                }
            }
            BufferedImage premiere = lecteur.read(0);
            if (l <= 0 || h <= 0) {
                l = premiere.getWidth();
                h = premiere.getHeight();
            }
            BufferedImage toile = new BufferedImage(l, h, BufferedImage.TYPE_INT_ARGB);
            for (int i = 0; i < nombre; i++) {
                BufferedImage image = i == 0 ? premiere : lecteur.read(i);
                Node meta = lecteur.getImageMetadata(i).getAsTree("javax_imageio_gif_image_1.0");
                Node descripteur = enfant(meta, "ImageDescriptor");
                Node controle = enfant(meta, "GraphicControlExtension");
                int x = descripteur == null ? 0 : entier(descripteur, "imageLeftPosition", 0);
                int y = descripteur == null ? 0 : entier(descripteur, "imageTopPosition", 0);
                int delai = controle == null ? 0 : entier(controle, "delayTime", 0);
                String effacement = controle == null ? "none" : texte(controle, "disposalMethod", "none");

                BufferedImage avant = "restoreToPrevious".equals(effacement) ? copie(toile) : null;
                Graphics2D g = toile.createGraphics();
                g.drawImage(image, x, y, null);
                g.dispose();
                recepteur.image(toile, delai);

                if ("restoreToBackgroundColor".equals(effacement)) {
                    Graphics2D e = toile.createGraphics();
                    e.setComposite(AlphaComposite.Clear);
                    e.fillRect(x, y, image.getWidth(), image.getHeight());
                    e.dispose();
                } else if (avant != null) {
                    toile = avant;
                }
            }
        } finally {
            lecteur.dispose();
        }
    }

    private static BufferedImage copie(BufferedImage source) {
        BufferedImage c = new BufferedImage(source.getWidth(), source.getHeight(), BufferedImage.TYPE_INT_ARGB);
        Graphics2D g = c.createGraphics();
        g.drawImage(source, 0, 0, null);
        g.dispose();
        return c;
    }

    private static BufferedImage mettreALaTaille(BufferedImage image, int largeur, int hauteur) {
        if (image.getWidth() == largeur && image.getHeight() == hauteur) return image;
        BufferedImage r = new BufferedImage(largeur, hauteur, BufferedImage.TYPE_INT_ARGB);
        Graphics2D g = r.createGraphics();
        // plus proche voisin : garde les aplats nets, sans couleurs intermédiaires
        g.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_NEAREST_NEIGHBOR);
        g.drawImage(image, 0, 0, largeur, hauteur, null);
        g.dispose();
        return r;
    }

    private byte[] convertir(BufferedImage image) {
        int l = image.getWidth(), h = image.getHeight();
        int[] argb = image.getRGB(0, 0, l, h, null, 0, l);
        byte[] sortie = new byte[l * h];
        int derniere = 0;
        byte derniereCouleur = couleur(0);
        for (int i = 0; i < argb.length; i++) {
            int p = argb[i];
            if (p != derniere) {
                derniere = p;
                derniereCouleur = couleur(p);
            }
            sortie[i] = derniereCouleur;
        }
        return sortie;
    }

    private static byte[][] decouper(byte[] pixels, int colonnes, int lignes) {
        int largeur = colonnes * 128;
        byte[][] tuiles = new byte[colonnes * lignes][];
        for (int r = 0; r < lignes; r++) {
            for (int c = 0; c < colonnes; c++) {
                byte[] t = new byte[128 * 128];
                for (int y = 0; y < 128; y++) {
                    System.arraycopy(pixels, (r * 128 + y) * largeur + c * 128, t, y * 128, 128);
                }
                tuiles[r * colonnes + c] = t;
            }
        }
        return tuiles;
    }

    static Patch[] difference(byte[][] avant, byte[][] apres) {
        List<Patch> liste = new ArrayList<>();
        for (int t = 0; t < apres.length; t++) {
            Patch p = differenceTuile(t, avant[t], apres[t]);
            if (p != null) liste.add(p);
        }
        return liste.toArray(new Patch[0]);
    }

    /** Plus petit rectangle qui contient tous les pixels changés, ou null si rien n'a changé. */
    static Patch differenceTuile(int tuile, byte[] avant, byte[] apres) {
        int minX = 128, minY = 128, maxX = -1, maxY = -1;
        for (int y = 0; y < 128; y++) {
            int base = y * 128;
            for (int x = 0; x < 128; x++) {
                if (avant[base + x] != apres[base + x]) {
                    if (x < minX) minX = x;
                    if (x > maxX) maxX = x;
                    if (y < minY) minY = y;
                    maxY = y;
                }
            }
        }
        if (maxX < 0) return null;
        int l = maxX - minX + 1, h = maxY - minY + 1;
        byte[] data = new byte[l * h];
        for (int y = 0; y < h; y++) {
            System.arraycopy(apres, (minY + y) * 128 + minX, data, y * l, l);
        }
        return new Patch(tuile, minX, minY, l, h, data);
    }

    private static Node enfant(Node parent, String nom) {
        for (Node n = parent.getFirstChild(); n != null; n = n.getNextSibling()) {
            if (nom.equals(n.getNodeName())) return n;
        }
        return null;
    }

    private static String texte(Node n, String attribut, String defaut) {
        NamedNodeMap a = n.getAttributes();
        Node v = a == null ? null : a.getNamedItem(attribut);
        return v == null ? defaut : v.getNodeValue();
    }

    private static int entier(Node n, String attribut, int defaut) {
        try {
            return Integer.parseInt(texte(n, attribut, String.valueOf(defaut)));
        } catch (NumberFormatException e) {
            return defaut;
        }
    }
}
