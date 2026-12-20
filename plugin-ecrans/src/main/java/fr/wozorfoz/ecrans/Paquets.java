package fr.wozorfoz.ecrans;

import org.bukkit.entity.Player;

import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.Optional;

/**
 * Construit et envoie directement les paquets de carte (ClientboundMapItemDataPacket).
 * Paper 1.21.9 tourne avec les noms Mojang : on y accède par réflexion,
 * pour compiler contre la seule API Paper comme les autres plugins.
 */
final class Paquets {

    private final Constructor<?> constructeurId;
    private final Constructor<?> constructeurPatch;
    private final Constructor<?> constructeurPaquet;

    private Method getHandle;
    private Field connexion;
    private Method envoyer;

    Paquets() throws ReflectiveOperationException {
        Class<?> mapId = Class.forName("net.minecraft.world.level.saveddata.maps.MapId");
        constructeurId = mapId.getConstructor(int.class);
        Class<?> patch = Class.forName("net.minecraft.world.level.saveddata.maps.MapItemSavedData$MapPatch");
        constructeurPatch = patch.getConstructor(int.class, int.class, int.class, int.class, byte[].class);
        Class<?> paquet = Class.forName("net.minecraft.network.protocol.game.ClientboundMapItemDataPacket");
        Constructor<?> trouve = null;
        for (Constructor<?> c : paquet.getConstructors()) {
            Class<?>[] t = c.getParameterTypes();
            if (t.length == 5 && t[0] == mapId && t[1] == byte.class && t[2] == boolean.class) {
                trouve = c;
                break;
            }
        }
        if (trouve == null) throw new NoSuchMethodException("constructeur de ClientboundMapItemDataPacket introuvable");
        constructeurPaquet = trouve;
    }

    /** Paquet prêt à l'envoi ; il peut être envoyé tel quel à plusieurs joueurs. */
    Object creer(int idCarte, Patch p) {
        try {
            Object id = constructeurId.newInstance(idCarte);
            Object patch = constructeurPatch.newInstance(p.x(), p.y(), p.largeur(), p.hauteur(), p.data());
            return constructeurPaquet.newInstance(id, (byte) 0, true, Optional.empty(), Optional.of(patch));
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("création du paquet de carte impossible", e);
        }
    }

    void envoyer(Player joueur, Object paquet) {
        try {
            if (envoyer == null) preparer(joueur, paquet);
            Object handle = getHandle.invoke(joueur);
            envoyer.invoke(connexion.get(handle), paquet);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("envoi du paquet de carte impossible", e);
        }
    }

    private void preparer(Player joueur, Object paquet) throws ReflectiveOperationException {
        getHandle = joueur.getClass().getMethod("getHandle");
        Object handle = getHandle.invoke(joueur);
        connexion = handle.getClass().getField("connection");
        Object conn = connexion.get(handle);
        for (Method m : conn.getClass().getMethods()) {
            if (m.getName().equals("send") && m.getParameterCount() == 1
                    && m.getParameterTypes()[0].isAssignableFrom(paquet.getClass())) {
                envoyer = m;
                return;
            }
        }
        throw new NoSuchMethodException("méthode send(Packet) introuvable");
    }
}
