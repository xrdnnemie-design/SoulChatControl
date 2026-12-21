package ru.soulsmp.soulcore.mixin;

import net.minecraft.network.packet.s2c.play.PlayerListS2CPacket;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Mutable;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.soulsmp.soulcore.SoulCore;

@Mixin(PlayerListS2CPacket.Entry.class)
public abstract class PlayerListEntryMixin {
    @Shadow @Final @Mutable private Text displayName;

    @Inject(method = "<init>(Lnet/minecraft/server/network/ServerPlayerEntity;)V", at = @At("TAIL"))
    private void soulcore$setTabPrefix(ServerPlayerEntity player, CallbackInfo ci) {
        Text prefixed = SoulCore.makeTabName(player);
        if (prefixed != null) {
            this.displayName = prefixed;
        }
    }
}
