package ru.soulsmp.soulcore.mixin;

import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.util.Identifier;
import net.minecraft.world.World;
import net.minecraft.client.MinecraftClient;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

import java.util.ArrayList;
import java.util.List;

@Mixin(net.minecraft.client.gui.hud.DebugHud.class)
public abstract class UnderEndDebugHudMixin {
    private static final RegistryKey<World> UNDEREND_KEY = RegistryKey.of(
            RegistryKeys.WORLD, Identifier.of("soulcore", "underend"));

    @ModifyVariable(method = "drawText", at = @At("HEAD"), argsOnly = true, ordinal = 0)
    private List<String> soulcore$scrambleCoordinates(List<String> original) {
        MinecraftClient client = MinecraftClient.getInstance();
        if (client.world == null || !client.world.getRegistryKey().equals(UNDEREND_KEY)) {
            return original;
        }

        List<String> changed = new ArrayList<>(original.size());
        for (String line : original) {
            if (line.startsWith("XYZ:") || line.startsWith("Block:") || line.startsWith("Chunk:")) {
                int separator = line.indexOf(':');
                changed.add(line.substring(0, separator + 1) + " §k" + line.substring(separator + 1) + "§r");
            } else {
                changed.add(line);
            }
        }
        return changed;
    }
}
