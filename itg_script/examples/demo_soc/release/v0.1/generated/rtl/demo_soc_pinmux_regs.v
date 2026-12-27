module demo_soc_pinmux_regs (
  input  wire pclk,
  input  wire presetn,
  input  wire [7:0] paddr,
  input  wire psel,
  input  wire penable,
  input  wire pwrite,
  input  wire [31:0] pwdata,
  input  wire [3:0] pstrb,
  output reg  [31:0] prdata,
  output wire pready,
  output reg  pslverr,
  input  wire [2:0] pprot,
  output reg  err_irq,
  output reg  [2:0] o_cfg_pad_gpio0_ds,
  output reg  [1:0] o_cfg_pad_gpio0_pull,
  output reg  o_cfg_pad_gpio0_schmitt,
  output reg  [2:0] o_cfg_pad_gpio1_ds,
  output reg  [1:0] o_cfg_pad_gpio1_pull,
  output reg  o_cfg_pad_gpio1_schmitt,
  output reg  [2:0] o_cfg_pad_spi0_ds,
  output reg  [1:0] o_cfg_pad_spi0_pull,
  output reg  o_cfg_pad_spi0_schmitt,
  output reg  [2:0] o_cfg_pad_tm0_ds,
  output reg  [1:0] o_cfg_pad_tm0_pull,
  output reg  o_cfg_pad_tm0_schmitt,
  output reg  o_sel_a_sel,
  output reg  o_sel_pad_spi0_sel,
  output reg  o_sel_pad_tm0_sel,
  output reg  o_bist_mode_bist_mode
);

  assign pready = 1'b1;

  localparam integer OFF_CFG_PAD_GPIO0 = 0;
  localparam integer OFF_CFG_PAD_GPIO1 = 4;
  localparam integer OFF_CFG_PAD_SPI0 = 8;
  localparam integer OFF_CFG_PAD_TM0 = 12;
  localparam integer OFF_SEL_A = 16;
  localparam integer OFF_SEL_PAD_SPI0 = 20;
  localparam integer OFF_SEL_PAD_TM0 = 24;
  localparam integer OFF_BIST_MODE = 28;

  wire wr_cfg_pad_gpio0 = psel & penable & pwrite & (paddr == OFF_CFG_PAD_GPIO0);
  wire rd_cfg_pad_gpio0 = psel & penable & ~pwrite & (paddr == OFF_CFG_PAD_GPIO0);
  wire sec_ok_cfg_pad_gpio0 = ~pprot[1];
  wire wr_cfg_pad_gpio1 = psel & penable & pwrite & (paddr == OFF_CFG_PAD_GPIO1);
  wire rd_cfg_pad_gpio1 = psel & penable & ~pwrite & (paddr == OFF_CFG_PAD_GPIO1);
  wire sec_ok_cfg_pad_gpio1 = 1'b1;
  wire wr_cfg_pad_spi0 = psel & penable & pwrite & (paddr == OFF_CFG_PAD_SPI0);
  wire rd_cfg_pad_spi0 = psel & penable & ~pwrite & (paddr == OFF_CFG_PAD_SPI0);
  wire sec_ok_cfg_pad_spi0 = 1'b1;
  wire wr_cfg_pad_tm0 = psel & penable & pwrite & (paddr == OFF_CFG_PAD_TM0);
  wire rd_cfg_pad_tm0 = psel & penable & ~pwrite & (paddr == OFF_CFG_PAD_TM0);
  wire sec_ok_cfg_pad_tm0 = 1'b1;
  wire wr_sel_a = psel & penable & pwrite & (paddr == OFF_SEL_A);
  wire rd_sel_a = psel & penable & ~pwrite & (paddr == OFF_SEL_A);
  wire sec_ok_sel_a = ~pprot[1];
  wire wr_sel_pad_spi0 = psel & penable & pwrite & (paddr == OFF_SEL_PAD_SPI0);
  wire rd_sel_pad_spi0 = psel & penable & ~pwrite & (paddr == OFF_SEL_PAD_SPI0);
  wire sec_ok_sel_pad_spi0 = 1'b1;
  wire wr_sel_pad_tm0 = psel & penable & pwrite & (paddr == OFF_SEL_PAD_TM0);
  wire rd_sel_pad_tm0 = psel & penable & ~pwrite & (paddr == OFF_SEL_PAD_TM0);
  wire sec_ok_sel_pad_tm0 = 1'b1;
  wire wr_bist_mode = psel & penable & pwrite & (paddr == OFF_BIST_MODE);
  wire rd_bist_mode = psel & penable & ~pwrite & (paddr == OFF_BIST_MODE);
  wire sec_ok_bist_mode = 1'b1;

  wire [2:0] wmask_cfg_pad_gpio0_ds = {pstrb[0], pstrb[0], pstrb[0]};
  wire [1:0] wmask_cfg_pad_gpio0_pull = {pstrb[0], pstrb[0]};
  wire [0:0] wmask_cfg_pad_gpio0_schmitt = pstrb[0];
  wire [2:0] wmask_cfg_pad_gpio1_ds = {pstrb[0], pstrb[0], pstrb[0]};
  wire [1:0] wmask_cfg_pad_gpio1_pull = {pstrb[0], pstrb[0]};
  wire [0:0] wmask_cfg_pad_gpio1_schmitt = pstrb[0];
  wire [2:0] wmask_cfg_pad_spi0_ds = {pstrb[0], pstrb[0], pstrb[0]};
  wire [1:0] wmask_cfg_pad_spi0_pull = {pstrb[0], pstrb[0]};
  wire [0:0] wmask_cfg_pad_spi0_schmitt = pstrb[0];
  wire [2:0] wmask_cfg_pad_tm0_ds = {pstrb[0], pstrb[0], pstrb[0]};
  wire [1:0] wmask_cfg_pad_tm0_pull = {pstrb[0], pstrb[0]};
  wire [0:0] wmask_cfg_pad_tm0_schmitt = pstrb[0];
  wire [0:0] wmask_sel_a_sel = pstrb[0];
  wire [0:0] wmask_sel_pad_spi0_sel = pstrb[0];
  wire [0:0] wmask_sel_pad_tm0_sel = pstrb[0];
  wire [0:0] wmask_bist_mode_bist_mode = pstrb[0];

  always @(posedge pclk or negedge presetn) begin
    if (!presetn) begin
      o_cfg_pad_gpio0_ds <= 3'd3;
      o_cfg_pad_gpio0_pull <= 2'd2;
      o_cfg_pad_gpio0_schmitt <= 1'd0;
      o_cfg_pad_gpio1_ds <= 3'd1;
      o_cfg_pad_gpio1_pull <= 2'd0;
      o_cfg_pad_gpio1_schmitt <= 1'd0;
      o_cfg_pad_spi0_ds <= 3'd2;
      o_cfg_pad_spi0_pull <= 2'd0;
      o_cfg_pad_spi0_schmitt <= 1'd1;
      o_cfg_pad_tm0_ds <= 3'd0;
      o_cfg_pad_tm0_pull <= 2'd1;
      o_cfg_pad_tm0_schmitt <= 1'd0;
      o_sel_a_sel <= 1'd0;
      o_sel_pad_spi0_sel <= 1'd0;
      o_sel_pad_tm0_sel <= 1'd0;
      o_bist_mode_bist_mode <= 1'd0;
    end else begin
      if (wr_cfg_pad_gpio0 & sec_ok_cfg_pad_gpio0) begin
        o_cfg_pad_gpio0_ds <= (o_cfg_pad_gpio0_ds & ~wmask_cfg_pad_gpio0_ds) | (pwdata[2:0] & wmask_cfg_pad_gpio0_ds);
        o_cfg_pad_gpio0_pull <= (o_cfg_pad_gpio0_pull & ~wmask_cfg_pad_gpio0_pull) | (pwdata[4:3] & wmask_cfg_pad_gpio0_pull);
        o_cfg_pad_gpio0_schmitt <= (o_cfg_pad_gpio0_schmitt & ~wmask_cfg_pad_gpio0_schmitt) | (pwdata[5:5] & wmask_cfg_pad_gpio0_schmitt);
      end
      if (wr_cfg_pad_gpio1 & sec_ok_cfg_pad_gpio1) begin
        o_cfg_pad_gpio1_ds <= (o_cfg_pad_gpio1_ds & ~wmask_cfg_pad_gpio1_ds) | (pwdata[2:0] & wmask_cfg_pad_gpio1_ds);
        o_cfg_pad_gpio1_pull <= (o_cfg_pad_gpio1_pull & ~wmask_cfg_pad_gpio1_pull) | (pwdata[4:3] & wmask_cfg_pad_gpio1_pull);
        o_cfg_pad_gpio1_schmitt <= (o_cfg_pad_gpio1_schmitt & ~wmask_cfg_pad_gpio1_schmitt) | (pwdata[5:5] & wmask_cfg_pad_gpio1_schmitt);
      end
      if (wr_cfg_pad_spi0 & sec_ok_cfg_pad_spi0) begin
        o_cfg_pad_spi0_ds <= (o_cfg_pad_spi0_ds & ~wmask_cfg_pad_spi0_ds) | (pwdata[2:0] & wmask_cfg_pad_spi0_ds);
        o_cfg_pad_spi0_pull <= (o_cfg_pad_spi0_pull & ~wmask_cfg_pad_spi0_pull) | (pwdata[4:3] & wmask_cfg_pad_spi0_pull);
        o_cfg_pad_spi0_schmitt <= (o_cfg_pad_spi0_schmitt & ~wmask_cfg_pad_spi0_schmitt) | (pwdata[5:5] & wmask_cfg_pad_spi0_schmitt);
      end
      if (wr_cfg_pad_tm0 & sec_ok_cfg_pad_tm0) begin
        o_cfg_pad_tm0_ds <= (o_cfg_pad_tm0_ds & ~wmask_cfg_pad_tm0_ds) | (pwdata[2:0] & wmask_cfg_pad_tm0_ds);
        o_cfg_pad_tm0_pull <= (o_cfg_pad_tm0_pull & ~wmask_cfg_pad_tm0_pull) | (pwdata[4:3] & wmask_cfg_pad_tm0_pull);
        o_cfg_pad_tm0_schmitt <= (o_cfg_pad_tm0_schmitt & ~wmask_cfg_pad_tm0_schmitt) | (pwdata[5:5] & wmask_cfg_pad_tm0_schmitt);
      end
      if (wr_sel_a & sec_ok_sel_a) begin
        o_sel_a_sel <= (o_sel_a_sel & ~wmask_sel_a_sel) | (pwdata[0:0] & wmask_sel_a_sel);
      end
      if (wr_sel_pad_spi0 & sec_ok_sel_pad_spi0) begin
        o_sel_pad_spi0_sel <= (o_sel_pad_spi0_sel & ~wmask_sel_pad_spi0_sel) | (pwdata[0:0] & wmask_sel_pad_spi0_sel);
      end
      if (wr_sel_pad_tm0 & sec_ok_sel_pad_tm0) begin
        o_sel_pad_tm0_sel <= (o_sel_pad_tm0_sel & ~wmask_sel_pad_tm0_sel) | (pwdata[0:0] & wmask_sel_pad_tm0_sel);
      end
      if (wr_bist_mode & sec_ok_bist_mode) begin
        o_bist_mode_bist_mode <= (o_bist_mode_bist_mode & ~wmask_bist_mode_bist_mode) | (pwdata[0:0] & wmask_bist_mode_bist_mode);
      end
    end
  end

  always @(*) begin
    prdata = {32{1'b0}};
    pslverr = 1'b0;
    case (paddr)
      OFF_CFG_PAD_GPIO0: begin
        if (pprot[1]) begin
          pslverr = 1'b1;
        end else begin
          prdata[2:0] = o_cfg_pad_gpio0_ds;
          prdata[4:3] = o_cfg_pad_gpio0_pull;
          prdata[5:5] = o_cfg_pad_gpio0_schmitt;
        end
      end
      OFF_CFG_PAD_GPIO1: begin
        if (1'b0) begin
          pslverr = 1'b1;
        end else begin
          prdata[2:0] = o_cfg_pad_gpio1_ds;
          prdata[4:3] = o_cfg_pad_gpio1_pull;
          prdata[5:5] = o_cfg_pad_gpio1_schmitt;
        end
      end
      OFF_CFG_PAD_SPI0: begin
        if (1'b0) begin
          pslverr = 1'b1;
        end else begin
          prdata[2:0] = o_cfg_pad_spi0_ds;
          prdata[4:3] = o_cfg_pad_spi0_pull;
          prdata[5:5] = o_cfg_pad_spi0_schmitt;
        end
      end
      OFF_CFG_PAD_TM0: begin
        if (1'b0) begin
          pslverr = 1'b1;
        end else begin
          prdata[2:0] = o_cfg_pad_tm0_ds;
          prdata[4:3] = o_cfg_pad_tm0_pull;
          prdata[5:5] = o_cfg_pad_tm0_schmitt;
        end
      end
      OFF_SEL_A: begin
        if (pprot[1]) begin
          pslverr = 1'b1;
        end else begin
          prdata[0:0] = o_sel_a_sel;
        end
      end
      OFF_SEL_PAD_SPI0: begin
        if (1'b0) begin
          pslverr = 1'b1;
        end else begin
          prdata[0:0] = o_sel_pad_spi0_sel;
        end
      end
      OFF_SEL_PAD_TM0: begin
        if (1'b0) begin
          pslverr = 1'b1;
        end else begin
          prdata[0:0] = o_sel_pad_tm0_sel;
        end
      end
      OFF_BIST_MODE: begin
        if (1'b0) begin
          pslverr = 1'b1;
        end else begin
          prdata[0:0] = o_bist_mode_bist_mode;
        end
      end
      default: begin
        prdata = {32{1'b0}};
      end
    endcase
  end

  wire sec_violation = ((paddr == OFF_CFG_PAD_GPIO0) | (paddr == OFF_SEL_A)) & pprot[1];
  always @(posedge pclk or negedge presetn) begin
    if (!presetn) begin
      err_irq <= 1'b0;
    end else begin
      err_irq <= psel & penable & ~pwrite & sec_violation;
    end
  end

endmodule
