package ru.soulsmp.soulcore.mixin;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.hud.DebugHud;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.util.Identifier;
import net.minecraft.world.World;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import java.util.ArrayList;
import java.util.List;

@Mixin(DebugHud.class)
public abstract class UnderEndDebugHudMixin {
    private static final RegistryKey<World> UNDEREND_KEY = RegistryKey.of(
            RegistryKeys.WORLD, Identifier.of("soulcore", "underend"));

    @Inject(method = "getLeftText", at = @At("RETURN"), cancellable = true)
    private void soulcore$scrambleCoordinates(CallbackInfoReturnable<List<String>> cir) {
        MinecraftClient client = MinecraftClient.getInstance();
        if (client.world == null || !client.world.getRegistryKey().equals(UNDEREND_KEY)) {
            return;
        }

        List<String> lines = cir.getReturnValue();
        List<String> scrambled = new ArrayList<>(lines.size());
        for (String line : lines) {
            if (line.startsWith("XYZ:") || line.startsWith("Block:") || line.startsWith("Chunk:")) {
                int separator = line.indexOf(':');
                scrambled.add(line.substring(0, separator + 1)
                        + " §k" + line.substring(separator + 1) + "§r");
            } else {
                scrambled.add(line);
            }
        }
        cir.setReturnValue(scrambled);
    }
}
