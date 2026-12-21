package ru.soulsmp.soulcore.mixin;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.hud.DebugHud;
import net.minecraft.util.Identifier;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import java.util.ArrayList;
import java.util.List;

@Mixin(DebugHud.class)
public abstract class WormholeDebugHudMixin {
    private static final String FROM = "0123456789-.";
    private static final String TO   = "⓪①②③④⑤⑥⑦⑧⑨−·";

    @Inject(method = "getLeftText", at = @At("RETURN"), cancellable = true)
    private void soulcore$distortCoordinates(CallbackInfoReturnable<List<String>> cir) {
        MinecraftClient client = MinecraftClient.getInstance();
        if (client.world == null || !client.world.getRegistryKey().getValue()
                .equals(Identifier.of("soulcore", "wormhole"))) return;

        List<String> original = cir.getReturnValue();
        List<String> changed = new ArrayList<>(original.size());
        for (String line : original) {
            if (line.startsWith("XYZ:") || line.startsWith("Block:") || line.startsWith("Chunk:")) {
                StringBuilder result = new StringBuilder(line.length());
                for (int i = 0; i < line.length(); i++) {
                    char c = line.charAt(i);
                    int index = FROM.indexOf(c);
                    result.append(index >= 0 ? TO.charAt(index) : c);
                }
                changed.add(result.toString());
            } else {
                changed.add(line);
            }
        }
        cir.setReturnValue(changed);
    }
}
