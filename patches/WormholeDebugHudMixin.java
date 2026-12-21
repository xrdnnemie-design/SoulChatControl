package ru.soulsmp.soulcore.mixin;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.hud.DebugHud;
import net.minecraft.util.Identifier;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

@Mixin(DebugHud.class)
public abstract class WormholeDebugHudMixin {
    private static final String GLITCH = "░▒▓╳╱╲⌁⌇⌗∴∷∿";
    private static final String DIGITS = "0123456789";
    private static final long FRAME_MS = 115L;

    @ModifyVariable(method = "drawText", at = @At("HEAD"), argsOnly = true, ordinal = 0)
    private List<String> soulcore$animateGlitch(List<String> original) {
        MinecraftClient client = MinecraftClient.getInstance();
        if (client.world == null || !client.world.getRegistryKey().getValue()
                .equals(Identifier.of("soulcore", "wormhole"))) return original;

        long phase = System.currentTimeMillis() / FRAME_MS;
        List<String> changed = new ArrayList<>(original.size());
        for (String line : original) {
            if (line.startsWith("XYZ:") || line.startsWith("Block:")
                    || line.startsWith("Chunk:") || line.startsWith("Facing:")
                    || line.startsWith("Biome:")) {
                changed.add(soulcore$glitch(line, phase));
            } else {
                changed.add(line);
            }
        }
        return changed;
    }

    private static String soulcore$glitch(String line, long phase) {
        Random random = new Random(line.hashCode() * 31L + phase * 0x9E3779B97F4A7C15L);
        StringBuilder out = new StringBuilder(line.length() + 8);
        for (int i = 0; i < line.length(); i++) {
            char c = line.charAt(i);
            if (DIGITS.indexOf(c) >= 0 && random.nextFloat() < 0.42f) {
                out.append(GLITCH.charAt(random.nextInt(GLITCH.length())));
            } else if (c != ' ' && random.nextFloat() < 0.035f) {
                out.append(GLITCH.charAt(random.nextInt(GLITCH.length())));
                out.append(c);
            } else {
                out.append(c);
            }
        }
        return out.toString();
    }
}
