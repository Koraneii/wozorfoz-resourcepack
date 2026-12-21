package fr.wozorfoz.ecrans;

import java.awt.Color;
import java.awt.Font;
import java.awt.FontMetrics;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;
import java.util.LinkedHashMap;
import java.util.Map;

/** Dessine du texte en aplats (sans lissage) à la taille d'un écran : titres, noms des orateurs, compte à rebours. */
final class Texte {

    static final Map<String, Color> COULEURS = new LinkedHashMap<>();
    static {
        COULEURS.put("noir", new Color(8, 6, 10)); COULEURS.put("blanc", new Color(245, 242, 240));
        COULEURS.put("rouge", new Color(225, 20, 35)); COULEURS.put("orange", new Color(255, 130, 20));
        COULEURS.put("jaune", new Color(255, 220, 40)); COULEURS.put("or", new Color(240, 190, 40));
        COULEURS.put("vert", new Color(60, 220, 60)); COULEURS.put("cyan", new Color(40, 220, 230));
        COULEURS.put("bleu", new Color(40, 90, 230)); COULEURS.put("bleu_nuit", new Color(10, 20, 60));
        COULEURS.put("violet", new Color(140, 40, 220)); COULEURS.put("magenta", new Color(230, 50, 200));
        COULEURS.put("rose", new Color(255, 130, 190));
    }

    /** lignes séparées par « | » ; la première est la plus grande si plusieurs lignes. */
    static BufferedImage dessiner(int largeur, int hauteur, Color fond, Color encre, String texte) {
        BufferedImage im = new BufferedImage(largeur, hauteur, BufferedImage.TYPE_INT_ARGB);
        Graphics2D g = im.createGraphics();
        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_OFF);
        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_OFF);
        g.setColor(fond);
        g.fillRect(0, 0, largeur, hauteur);
        String[] lignes = texte.split("\\|");
        double[] poids = new double[lignes.length];
        double total = 0;
        for (int i = 0; i < lignes.length; i++) { poids[i] = i == 0 && lignes.length > 1 ? 1.6 : 1.0; total += poids[i]; }
        int marge = Math.max(8, Math.min(largeur, hauteur) / 12);
        double dispo = hauteur - 2.0 * marge;
        int y = marge;
        g.setColor(encre);
        for (int i = 0; i < lignes.length; i++) {
            String l = lignes[i].trim();
            int hLigne = (int) (dispo * poids[i] / total);
            int taille = Math.max(8, (int) (hLigne * 0.78));
            Font f = new Font(Font.SANS_SERIF, Font.BOLD, taille);
            FontMetrics m = g.getFontMetrics(f);
            while (taille > 8 && m.stringWidth(l) > largeur - 2 * marge) {
                taille -= Math.max(1, taille / 12);
                f = new Font(Font.SANS_SERIF, Font.BOLD, taille);
                m = g.getFontMetrics(f);
            }
            g.setFont(f);
            int base = y + (hLigne + m.getAscent() - m.getDescent()) / 2;
            g.drawString(l, (largeur - m.stringWidth(l)) / 2, base);
            y += hLigne;
        }
        g.dispose();
        return im;
    }
}
