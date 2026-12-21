package ru.soulsmp.soulcore.mixin;

import net.minecraft.network.packet.c2s.play.ClientCommandC2SPacket;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.server.network.ServerPlayNetworkHandler;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.Identifier;
import net.minecraft.world.World;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(ServerPlayNetworkHandler.class)
public abstract class WormholeFlightMixin {
    private static final RegistryKey<World> SOULCORE_WORMHOLE = RegistryKey.of(
            RegistryKeys.WORLD, Identifier.of("soulcore", "wormhole"));

    @Shadow @Final private ServerPlayerEntity player;

    @Inject(method = "onClientCommand", at = @At("HEAD"), cancellable = true)
    private void soulcore$denyElytraStart(ClientCommandC2SPacket packet, CallbackInfo ci) {
        if (player.getWorld().getRegistryKey().equals(SOULCORE_WORMHOLE)
                && packet.getMode() == ClientCommandC2SPacket.Mode.START_FALL_FLYING) {
            ci.cancel();
        }
    }
}
